"""Sayfayı yenile düğmesi."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KioskConfigEntry
from .entity import KioskEntity


async def async_setup_entry(hass: HomeAssistant, entry: KioskConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([KioskReload(entry.runtime_data, "reload")])


class KioskReload(KioskEntity, ButtonEntity):
    _attr_icon = "mdi:refresh"

    async def async_press(self) -> None:
        await self.coordinator.send("reload")
