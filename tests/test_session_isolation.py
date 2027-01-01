"""Regression tests for BookBeat's Home Assistant HTTP session lifecycle.

Stub the HA boundary (CI intentionally does not install Home Assistant) but use
real aiohttp sessions and cookie jars, a shared connector, and synthetic tokens.
No network requests or real accounts are needed.
"""
import asyncio
from contextlib import ExitStack
from datetime import datetime
import importlib
from pathlib import Path
import sys
import types
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
from yarl import URL


class ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()


class Coordinator:
    def __init__(self, _hass, _logger, *, update_method, **kwargs):
        self.update_method = update_method

    async def async_config_entry_first_refresh(self):
        await self.update_method()


class TestSessionIsolation(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.connector = aiohttp.TCPConnector()
        self.shared = aiohttp.ClientSession(connector=self.connector)
        self.sessions = []
        self.entry_cleanups = []
        self.current_entry = None
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.addAsyncCleanup(self.cleanup_sessions)

        def session_factory(hass, *, auto_cleanup=True):
            session = aiohttp.ClientSession(connector=self.connector)
            self.sessions.append(session)
            if auto_cleanup:
                self.entry_cleanups.append((self.current_entry, session.detach))
            return session

        self.factory = MagicMock(side_effect=session_factory)
        modules = {}
        # Stub only the HA imports that the entry points actually use.
        def module(name, **values):
            m = types.ModuleType(name)
            m.__dict__.update(values)
            modules[name] = m
            return m

        ha = module("homeassistant")
        ha.config_entries = module("homeassistant.config_entries", ConfigFlow=ConfigFlow)
        module("homeassistant.const", CONF_COUNTRY="country", CONF_EMAIL="email",
               CONF_PASSWORD="password", Platform=types.SimpleNamespace(SENSOR="sensor"))
        module("homeassistant.exceptions", ConfigEntryAuthFailed=type("AuthFailed", (Exception,), {}))
        module("homeassistant.util", dt=types.SimpleNamespace(now=datetime.now))
        module("homeassistant.helpers")
        module("homeassistant.helpers.aiohttp_client", async_create_clientsession=self.factory,
               async_get_clientsession=MagicMock(return_value=self.shared))
        module("homeassistant.helpers.update_coordinator", DataUpdateCoordinator=Coordinator,
               UpdateFailed=type("UpdateFailed", (Exception,), {}))
        module("homeassistant.helpers.selector", CountrySelector=MagicMock(),
               CountrySelectorConfig=MagicMock(), TextSelector=MagicMock(),
               TextSelectorConfig=MagicMock(), TextSelectorType=types.SimpleNamespace(
                   EMAIL="email", PASSWORD="password"))
        module("voluptuous", Schema=MagicMock(), Required=MagicMock(), UNDEFINED=object())
        # Use a unique package name so the existing pure-client tests remain unaffected.
        self.stack.enter_context(patch.dict(sys.modules, modules))
        spec = importlib.util.spec_from_file_location(
            "bookbeat_session_test",
            Path(__file__).resolve().parents[1] / "custom_components/bookbeat/__init__.py",
            submodule_search_locations=[
                str(Path(__file__).resolve().parents[1] / "custom_components/bookbeat")
            ],
        )
        self.integration = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = self.integration
        spec.loader.exec_module(self.integration)
        self.flow_module = importlib.import_module(f"{spec.name}.config_flow")
        self.client = importlib.import_module(f"{spec.name}.client")
        self.hass = types.SimpleNamespace(
            config=types.SimpleNamespace(country="DE"),
            config_entries=types.SimpleNamespace(
                async_update_entry=MagicMock(side_effect=lambda entry, **kw: setattr(entry, "data", kw["data"])),
                async_forward_entry_setups=AsyncMock(),
                async_unload_platforms=AsyncMock(return_value=True),
            ),
        )
        self.url = URL("https://www.bookbeat.com/")
        self.user_input = {"country": "DE", "email": "test@example.invalid", "password": "synthetic"}

    async def cleanup_sessions(self):
        for session in self.sessions:
            if not session.closed:
                session.detach()
        await self.shared.close()

    def flow(self, entry=None):
        flow = self.flow_module.BookBeatFlow()
        flow.hass = self.hass
        flow._async_current_entries = MagicMock(return_value=[])
        flow._get_reauth_entry = MagicMock(return_value=entry)
        flow.async_show_form = MagicMock(side_effect=lambda **kw: kw)
        flow.async_set_unique_id = AsyncMock()
        flow._abort_if_unique_id_configured = MagicMock()
        flow.async_create_entry = MagicMock(side_effect=lambda **kw: kw)
        flow.async_abort = MagicMock(side_effect=lambda **kw: kw)
        flow.async_update_reload_and_abort = MagicMock(side_effect=lambda _entry, **kw: kw)
        return flow

    async def login(self, client, *_args):
        # Simulate authentication setting a cookie, and retaining explicit tokens.
        self.assertNotIn("bb_token", client.session.cookie_jar.filter_cookies(self.url))
        client.session.cookie_jar.update_cookies({"bb_token": "temporary"}, response_url=self.url)
        client.tokens["bb_token"] = "synthetic-token"

    async def read(self, client):
        self.assertEqual(client.session.cookie_jar.filter_cookies(self.url)["bb_token"].value,
                         "temporary")
        return {"1": object()}

    def assert_transient_sessions_detached(self):
        self.assertTrue(all(session.closed for session in self.sessions))
        self.assertFalse(self.connector.closed)
        self.assertFalse(self.shared.closed)
        self.assertNotIn("bb_token", self.shared.cookie_jar.filter_cookies(self.url))
        self.assertFalse(self.entry_cleanups)
        self.assertTrue(all(call.kwargs == {"auto_cleanup": False}
                            for call in self.factory.call_args_list))
        self.assertEqual(len({id(s.cookie_jar) for s in self.sessions}), len(self.sessions))

    def mock_login(self):
        async def login(client, *args):
            return await self.login(client, *args)
        return login

    def mock_read(self):
        async def read(client):
            return await self.read(client)
        return read

    async def test_success_and_retry_have_independent_cookie_jars(self):
        flow = self.flow()
        await flow.async_step_user()
        self.factory.assert_not_called()
        with patch.object(self.client.BookBeat, "login", self.mock_login()), \
             patch.object(self.client.BookBeat, "read", self.mock_read()):
            for _ in range(2):
                result = await flow.async_step_user(self.user_input)
                self.assertEqual(result["data"]["tokens"], {"bb_token": "synthetic-token"})
                self.assertEqual(result["data"]["profiles"], ["1"])
        self.assertEqual(len(self.sessions), 2)
        self.assert_transient_sessions_detached()

    async def test_failed_attempts_and_cancellation_detach(self):
        flow = self.flow()
        for error, expected in ((self.client.LoginRequired, "invalid_auth"),
                                (self.client.VerificationRequired, "verification"),
                                (self.client.BookBeatError, "cannot_connect")):
            async def fail(client, *_args):
                await self.login(client)
                raise error()
            with patch.object(self.client.BookBeat, "login", fail):
                result = await flow.async_step_user(self.user_input)
                self.assertEqual(result["errors"], {"base": expected})
        with patch.object(self.client.BookBeat, "login", AsyncMock(side_effect=asyncio.CancelledError)):
            with self.assertRaises(asyncio.CancelledError):
                await flow.async_step_user(self.user_input)
        self.assertEqual(len(self.sessions), 4)
        self.assert_transient_sessions_detached()

    async def test_read_failure_and_duplicate_abort_detach(self):
        flow = self.flow()
        with patch.object(self.client.BookBeat, "login", self.mock_login()), \
             patch.object(self.client.BookBeat, "read",
                          AsyncMock(side_effect=self.client.BookBeatError)):
            result = await flow.async_step_user(self.user_input)
            self.assertEqual(result["errors"], {"base": "cannot_connect"})
        flow._abort_if_unique_id_configured.side_effect = RuntimeError("duplicate abort")
        with patch.object(self.client.BookBeat, "login", self.mock_login()), \
             patch.object(self.client.BookBeat, "read", self.mock_read()):
            with self.assertRaisesRegex(RuntimeError, "duplicate abort"):
                await flow.async_step_user(self.user_input)
        self.assertEqual(len(self.sessions), 2)
        self.assert_transient_sessions_detached()

    async def test_reauth_wrong_account_and_valid_account(self):
        entry = types.SimpleNamespace(data={"country": "DE", "profiles": ["2"], "tokens": {}})
        flow = self.flow(entry)
        with patch.object(self.client.BookBeat, "login", self.mock_login()), \
             patch.object(self.client.BookBeat, "read", self.mock_read()):
            result = await flow.async_step_reauth_confirm(self.user_input)
            self.assertEqual(result, {"reason": "wrong_account"})
            flow.async_update_reload_and_abort.assert_not_called()
            entry.data["profiles"] = ["1"]
            result = await flow.async_step_reauth_confirm(self.user_input)
            self.assertEqual(result["data_updates"]["tokens"], {"bb_token": "synthetic-token"})
        self.assert_transient_sessions_detached()

    async def test_entry_refresh_and_unload_leave_other_sessions_intact(self):
        async def update_read(client):
            client.session.cookie_jar.update_cookies(
                {"bb_token": client.tokens["bb_token"]}, response_url=self.url)
            client.tokens["bb_refreshtoken"] = "renewed"
            return {"1": object()}

        entry1 = types.SimpleNamespace(data={"tokens": {"bb_token": "first"}})
        entry2 = types.SimpleNamespace(data={"tokens": {"bb_token": "second"}})
        with patch.object(self.client.BookBeat, "read", update_read), \
             patch.object(self.integration.Details, "enrich", AsyncMock(return_value={})):
            for entry in (entry1, entry2):
                self.current_entry = entry
                self.assertTrue(await self.integration.async_setup_entry(self.hass, entry))
            first, second = self.sessions
            self.assertIsNot(first.cookie_jar, second.cookie_jar)
            self.assertEqual(first.cookie_jar.filter_cookies(self.url)["bb_token"].value, "first")
            self.assertEqual(second.cookie_jar.filter_cookies(self.url)["bb_token"].value, "second")
            self.assertEqual(entry1.data["tokens"]["bb_refreshtoken"], "renewed")
            self.assertEqual(entry2.data["tokens"]["bb_refreshtoken"], "renewed")
            await entry1.runtime_data.update_method()
            self.assertEqual(len(self.sessions), 2)
            self.assertTrue(await self.integration.async_unload_entry(self.hass, entry1))
            # The real HA helper registers this callback on entry unload.
            self.entry_cleanups[0][1]()
            self.assertTrue(first.closed)
            self.assertFalse(second.closed)
            self.assertFalse(self.connector.closed)
            self.assertFalse(self.shared.closed)
            self.current_entry = entry1
            self.assertTrue(await self.integration.async_setup_entry(self.hass, entry1))
            third = self.sessions[2]
            self.assertIsNot(first.cookie_jar, third.cookie_jar)
            self.assertFalse(third.closed)
            self.assertNotIn("bb_token", self.shared.cookie_jar.filter_cookies(self.url))
            self.assertTrue(all(not call.kwargs for call in self.factory.call_args_list))
