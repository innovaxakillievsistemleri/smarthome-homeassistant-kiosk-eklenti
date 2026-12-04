"""Pil yüzdesi ve açık sayfa adresi."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KioskConfigEntry
from .entity import KioskEntity


async def async_setup_entry(hass: HomeAssistant, entry: KioskConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    add([KioskBattery(coordinator, "battery"), KioskIp(coordinator, "ip")])


class KioskBattery(KioskEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> int | None:
        level = (self.coordinator.data or {}).get("batteryLevel")
        return level if isinstance(level, int) and level >= 0 else None


class KioskIp(KioskEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:ip-network"

    @property
    def native_value(self) -> str | None:
        return (self.coordinator.data or {}).get("ip")
