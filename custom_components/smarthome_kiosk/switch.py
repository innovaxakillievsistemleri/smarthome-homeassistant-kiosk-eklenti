"""Ekran ve ekran koruyucu anahtarları."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KioskConfigEntry
from .entity import KioskEntity


async def async_setup_entry(hass: HomeAssistant, entry: KioskConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    add([
        KioskSwitch(coordinator, "screen", "screenOn", "screenOn", "screenOff", "mdi:tablet"),
        KioskSwitch(coordinator, "screensaver", "screensaver", "screensaverOn", "screensaverOff", "mdi:sleep"),
    ])


class KioskSwitch(KioskEntity, SwitchEntity):
    def __init__(self, coordinator, key, field, on_cmd, off_cmd, icon) -> None:
        super().__init__(coordinator, key)
        self._field = field
        self._on = on_cmd
        self._off = off_cmd
        self._attr_icon = icon

    @property
    def is_on(self) -> bool | None:
        value = (self.coordinator.data or {}).get(self._field)
        return None if value is None else bool(value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.send(self._on)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.send(self._off)
