"""Ekran parlaklığı (0-100)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KioskConfigEntry
from .entity import KioskEntity


async def async_setup_entry(hass: HomeAssistant, entry: KioskConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([KioskBrightness(entry.runtime_data, "brightness")])


class KioskBrightness(KioskEntity, NumberEntity):
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:brightness-6"

    @property
    def native_value(self) -> float | None:
        return (self.coordinator.data or {}).get("brightness")

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.send("brightness", int(round(value)))
