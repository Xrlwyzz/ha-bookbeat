"""Validate once, persist only renewable BookBeat session data."""
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_COUNTRY, CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import (
    CountrySelector, CountrySelectorConfig, TextSelector, TextSelectorConfig, TextSelectorType,
)

from . import DOMAIN
from .client import (
    CURRENCIES, LEGACY_COUNTRY, BookBeat, BookBeatError, LoginRequired, VerificationRequired,
)


def sign_in_schema(country):
    """Suggest the server country only if BookBeat offers that market."""
    return vol.Schema({
        vol.Required(CONF_COUNTRY, default=country if country in CURRENCIES else vol.UNDEFINED):
            CountrySelector(CountrySelectorConfig(countries=sorted(CURRENCIES))),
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
        entry = self._get_reauth_entry() if step == "reauth_confirm" else None
        country = entry.data.get(CONF_COUNTRY, LEGACY_COUNTRY) if entry else self.hass.config.country
        if user_input is not None:
            country = user_input[CONF_COUNTRY]
            # Each sign-in (including retries and reauth) needs its own cookie jar.
            session = async_create_clientsession(self.hass, auto_cleanup=False)
            try:
                client = BookBeat(session, country=country)
                await client.login(user_input[CONF_EMAIL], user_input[CONF_PASSWORD])
                readings = await client.read()
            except LoginRequired:
                errors["base"] = "invalid_auth"
            except VerificationRequired:
                errors["base"] = "verification"
            except BookBeatError:
                errors["base"] = "cannot_connect"
            else:
                data = {
                    CONF_COUNTRY: country, "tokens": dict(client.tokens), "profiles": list(readings),
                }
                if entry is not None:
                    if not set(readings).intersection(entry.data["profiles"]):
                        return self.async_abort(reason="wrong_account")
                    return self.async_update_reload_and_abort(entry, data_updates=data)
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="BookBeat", data=data)
            finally:
                # HA owns the connector; closing this session would close it.
                session.detach()
        return self.async_show_form(step_id=step, data_schema=sign_in_schema(country), errors=errors)
