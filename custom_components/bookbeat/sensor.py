"""One duration sensor per BookBeat profile."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    known = set()

    @callback
    def discover():
        new = [key for key in coordinator.data if key not in known]
        if new:
            known.update(new)
            async_add_entities(Remaining(coordinator, key) for key in new)

    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))


class Remaining(CoordinatorEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:headphones"
    _attr_has_entity_name = True
    _attr_translation_key = "remaining"

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{key}_remaining"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key)}, name=f"BookBeat {coordinator.data[key].name}",
            manufacturer="BookBeat", model="Profil",
        )

    @property
    def available(self):
        return super().available and self.key in self.coordinator.data

    @property
    def native_value(self):
        profile = self.coordinator.data.get(self.key)
        return round(profile.remaining / 60, 4) if profile else None

    @property
    def extra_state_attributes(self):
        profile = self.coordinator.data.get(self.key)
        if profile is None:
            return {}
        hours, minutes = divmod(profile.remaining, 60)
        return {
            "profil": profile.name,
            "restzeit": f"{hours} h {minutes:02d} min",
            "restminuten": profile.remaining,
            "kontingent_stunden": profile.allowance / 60,
            "verbraucht_minuten": profile.used,
            "bezahlt_bis": profile.paid_until,
        }
