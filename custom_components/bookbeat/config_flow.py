"""Validate once, persist only renewable BookBeat session data."""
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from . import DOMAIN
from .client import BookBeat, BookBeatError, LoginRequired, VerificationRequired

SCHEMA = vol.Schema({
    vol.Required(CONF_EMAIL): TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL)),
    vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
})


class BookBeatFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return await self._sign_in("user", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._sign_in("reauth_confirm", user_input)

    async def _sign_in(self, step, user_input):
        errors = {}
        if user_input is not None:
            client = BookBeat(async_get_clientsession(self.hass))
            try:
                await client.login(user_input[CONF_EMAIL], user_input[CONF_PASSWORD])
                readings = await client.read()
            except LoginRequired:
                errors["base"] = "invalid_auth"
            except VerificationRequired:
                errors["base"] = "verification"
            except BookBeatError:
                errors["base"] = "cannot_connect"
            else:
                data = {"tokens": dict(client.tokens), "profiles": list(readings)}
                if step == "reauth_confirm":
                    entry = self._get_reauth_entry()
                    if not set(readings).intersection(entry.data["profiles"]):
                        return self.async_abort(reason="wrong_account")
                    return self.async_update_reload_and_abort(entry, data_updates=data)
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="BookBeat", data=data)
        return self.async_show_form(step_id=step, data_schema=SCHEMA, errors=errors)
