"""BookBeat listening time."""
from datetime import timedelta
import logging

from homeassistant.util import dt as dt_util
from homeassistant.const import CONF_COUNTRY, Platform
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import LEGACY_COUNTRY, BookBeat, BookBeatError, LoginRequired
from .details import Details

DOMAIN = "bookbeat"
PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass, entry):
    client = BookBeat(
        async_create_clientsession(hass), entry.data["tokens"],
        country=entry.data.get(CONF_COUNTRY, LEGACY_COUNTRY),
    )
    details = Details(client)

    async def update():
        try:
            readings = await client.read()
            return await details.enrich(readings, dt_util.now().date())
        except LoginRequired:
            raise ConfigEntryAuthFailed("BookBeat login expired") from None
        except BookBeatError as err:
            raise UpdateFailed(str(err)) from None
        finally:
            if client.tokens != entry.data["tokens"]:
                hass.config_entries.async_update_entry(
                    entry, data={**entry.data, "tokens": dict(client.tokens)}
                )

    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name=DOMAIN, config_entry=entry,
        update_interval=timedelta(minutes=15), update_method=update,
        always_update=False,
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
