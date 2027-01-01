"""Read-only BookBeat sensors. Titles are live attributes excluded from Recorder."""
from datetime import datetime, time

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import DOMAIN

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
    return "Aktiv" if reading.renewal else "Keine Verlängerung"


# Display name, icon, class, unit, statistics, value function
PROFILE = {
    "remaining": (None, "headphones", DURATION, H, MEAN, lambda r: round(r.profile.remaining / 60, 4)),
    "used": ("Verbraucht", "clock-check-outline", DURATION, H, SensorStateClass.TOTAL,
             lambda r: round(r.profile.used / 60, 4)),
    "allowance": ("Kontingent", "clock-outline", DURATION, H, None, lambda r: r.profile.allowance / 60),
    "percent": ("Auslastung", "percent", None, PERCENTAGE, MEAN, lambda r: r.percent),
    "end": ("Bezahlt bis", "calendar-end", DATE, None, None, lambda r: r.end),
    "days": ("Resttage", "calendar-clock", DURATION, UnitOfTime.DAYS, None, lambda r: r.days),
    "average": ("Tagesdurchschnitt", "chart-line", DURATION, MIN, None, lambda r: rounded(r.average)),
    "budget": ("Tagesbudget", "timer-outline", DURATION, MIN, None, lambda r: rounded(r.budget)),
    "projection": ("Reichweite", "calendar-range", None, None, None, lambda r: r.projection),
    "renewal": ("Profilstatus", "account-check-outline", None, None, None, renewal),
    "books": ("Hörbücher", "bookshelf", None, None, None,
              lambda r: len(r.books) if r.books is not None else None),
}
ACCOUNT = {
    "tariff": ("Tarif", "ticket-outline", None, None, None, lambda r: r.account.tariff),
    "status": ("Abostatus", "calendar-sync", None, None, None, lambda r: r.account.status),
    "payment": ("Nächste Zahlung", "calendar-month", DATE, None, None, lambda r: r.account.payment),
    "price": ("Rechnungsbetrag", "cash", SensorDeviceClass.MONETARY, "EUR", None, lambda r: r.account.price),
}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    known = set()
    async_add_entities([BookBeatSensor(coordinator, None, k, v) for k, v in ACCOUNT.items()])

    @callback
    def discover():
        new = [key for key in coordinator.data if key not in known]
        if new:
            known.update(new)
            async_add_entities([BookBeatSensor(coordinator, key, k, v)
                                for key in new for k, v in PROFILE.items()])

    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))


class BookBeatSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _unrecorded_attributes = frozenset({"titel"})

    def __init__(self, coordinator, key, kind, definition):
        super().__init__(coordinator)
        self.key = key
        self.kind = kind
        name, icon, device_class, unit, statistics, self.read = definition
        self._attr_unique_id = f"{key or 'account'}_{kind}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key or "account")},
            name=f"BookBeat {coordinator.data[key].profile.name}" if key else "BookBeat Abo",
            manufacturer="BookBeat", model="Profil" if key else "Konto",
        )
        if kind == "remaining":
            self._attr_translation_key = "remaining"
        else:
            self._attr_name = name
        self._attr_icon = f"mdi:{icon}"
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = statistics
        if unit in (H, "EUR"):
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
            return {"titel": [{"name": t, "dauer": d} for t, d in reading.books or ()]}
        if self.kind != "remaining":
            return {}
        profile = reading.profile
        hours, minutes = divmod(profile.remaining, 60)
        return {
            "profil": profile.name,
            "restzeit": f"{hours} h {minutes:02d} min",
            "restminuten": profile.remaining,
            "kontingent_stunden": profile.allowance / 60,
            "verbraucht_minuten": profile.used,
            "bezahlt_bis": profile.paid_until,
            "periodenbeginn": reading.start.isoformat() if reading.start else None,
        }
