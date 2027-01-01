"""Read-only BookBeat sensors. Titles are live attributes excluded from Recorder."""
from datetime import datetime, time

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import CONF_COUNTRY, PERCENTAGE, UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import DOMAIN
from .client import CURRENCIES, LEGACY_COUNTRY

DURATION = SensorDeviceClass.DURATION
DATE = SensorDeviceClass.DATE
MEAN = SensorStateClass.MEASUREMENT
H = UnitOfTime.HOURS
MIN = UnitOfTime.MINUTES


def rounded(value):
    return round(value, 1) if value is not None else None


def renewal(reading):
    if reading.renewal is None:
        return None
    return "active" if reading.renewal else "not_renewing"


# Keys correspond to entity.sensor in each translation file.
# Icon, device class, unit, statistics, value function.
PROFILE = {
    "remaining": ("headphones", DURATION, H, MEAN, lambda r: round(r.profile.remaining / 60, 4)),
    "used": ("clock-check-outline", DURATION, H, SensorStateClass.TOTAL,
             lambda r: round(r.profile.used / 60, 4)),
    "allowance": ("clock-outline", DURATION, H, None, lambda r: r.profile.allowance / 60),
    "percent": ("percent", None, PERCENTAGE, MEAN, lambda r: r.percent),
    "end": ("calendar-end", DATE, None, None, lambda r: r.end),
    "days": ("calendar-clock", DURATION, UnitOfTime.DAYS, None, lambda r: r.days),
    "average": ("chart-line", DURATION, MIN, None, lambda r: rounded(r.average)),
    "budget": ("timer-outline", DURATION, MIN, None, lambda r: rounded(r.budget)),
    "projection": ("calendar-range", None, None, None, lambda r: r.projection),
    "renewal": ("account-check-outline", SensorDeviceClass.ENUM, None, None, renewal),
    "books": ("bookshelf", None, None, None,
              lambda r: len(r.books) if r.books is not None else None),
}
ACCOUNT = {
    "tariff": ("ticket-outline", None, None, None, lambda r: r.account.tariff),
    "status": ("calendar-sync", SensorDeviceClass.ENUM, None, None, lambda r: r.account.status),
    "payment": ("calendar-month", DATE, None, None, lambda r: r.account.payment),
    "price": ("cash", SensorDeviceClass.MONETARY, None, None, lambda r: r.account.price),
}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    # Device metadata and dynamic attributes are shared by all clients.
    # Load these labels in the server language with HA's English fallback.
    strings = await async_get_translations(hass, hass.config.language, "common", [DOMAIN])
    prefix = f"component.{DOMAIN}.common."
    labels = {key.removeprefix(prefix): value for key, value in strings.items()
              if key.startswith(prefix)}
    known = set()
    async_add_entities([BookBeatSensor(coordinator, labels, None, k, v) for k, v in ACCOUNT.items()])

    @callback
    def discover():
        new = [key for key in coordinator.data if key not in known]
        if new:
            known.update(new)
            async_add_entities([BookBeatSensor(coordinator, labels, key, k, v)
                                for key in new for k, v in PROFILE.items()])

    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))


class BookBeatSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _unrecorded_attributes = frozenset({"titel"})

    def __init__(self, coordinator, labels, key, kind, definition):
        super().__init__(coordinator)
        self.key = key
        self.kind = kind
        self.labels = labels
        icon, device_class, unit, statistics, self.read = definition
        if kind == "price":
            unit = CURRENCIES[coordinator.config_entry.data.get(CONF_COUNTRY, LEGACY_COUNTRY)]
        self._attr_unique_id = f"{key or 'account'}_{kind}"
        if key:
            profile_name = coordinator.data[key].profile.name or labels.get("profile", "Profile")
            device_name = f"BookBeat {profile_name}"
            model = labels.get("profile", "Profile")
        else:
            device_name = labels.get("subscription", "BookBeat subscription")
            model = labels.get("account", "Account")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key or "account")},
            name=device_name, manufacturer="BookBeat", model=model,
        )
        self._attr_translation_key = kind
        if device_class == SensorDeviceClass.ENUM:
            self._attr_options = ["active", "not_renewing"]
        self._attr_icon = f"mdi:{icon}"
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = statistics
        if unit == H or kind == "price":
            self._attr_suggested_display_precision = 2

    @property
    def reading(self):
        data = self.coordinator.data
        return data.get(self.key) if self.key else next(iter(data.values()), None)

    @property
    def available(self):
        return super().available and self.reading is not None

    @property
    def native_value(self):
        return self.read(self.reading) if self.reading else None

    @property
    def last_reset(self):
        if self.kind == "used" and self.reading and self.reading.start:
            return datetime.combine(self.reading.start, time.min, dt_util.now().tzinfo)
        return None

    @property
    def extra_state_attributes(self):
        reading = self.reading
        if reading is None:
            return {}
        if self.kind == "books":
            # Keep attribute keys stable for existing dashboards and templates.
            fallback = self.labels.get("audiobook", "Audiobook")
            return {"titel": [
                {"name": title or f"{fallback} {index}", "dauer": duration}
                for index, (title, duration) in enumerate(reading.books or (), 1)
            ]}
        if self.kind != "remaining":
            return {}
        profile = reading.profile
        hours, minutes = divmod(profile.remaining, 60)
        return {
            "profil": profile.name or self.labels.get("profile", "Profile"),
            "restzeit": f"{hours} h {minutes:02d} min",
            "restminuten": profile.remaining,
            "kontingent_stunden": profile.allowance / 60,
            "verbraucht_minuten": profile.used,
            "bezahlt_bis": profile.paid_until,
            "periodenbeginn": reading.start.isoformat() if reading.start else None,
        }
