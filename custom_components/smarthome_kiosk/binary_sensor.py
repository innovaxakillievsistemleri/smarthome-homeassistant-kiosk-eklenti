"""Şarj durumu ve kamera ile hareket algılama."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KioskConfigEntry
from .entity import KioskEntity


async def async_setup_entry(hass: HomeAssistant, entry: KioskConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    add([
        KioskBinary(coordinator, "charging", "charging", BinarySensorDeviceClass.BATTERY_CHARGING),
        KioskBinary(coordinator, "motion", "motion", BinarySensorDeviceClass.MOTION),
    ])


class KioskBinary(KioskEntity, BinarySensorEntity):
    def __init__(self, coordinator, key, field, device_class) -> None:
        super().__init__(coordinator, key)
        self._field = field
        self._attr_device_class = device_class

    @property
    def is_on(self) -> bool | None:
        value = (self.coordinator.data or {}).get(self._field)
        return None if value is None else bool(value)
