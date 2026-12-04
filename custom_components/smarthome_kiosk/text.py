"""Tablette açık sayfanın adresi; değiştirilince tablet yeni sayfayı açar."""

from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KioskConfigEntry
from .entity import KioskEntity


async def async_setup_entry(hass: HomeAssistant, entry: KioskConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([KioskUrl(entry.runtime_data, "url")])


class KioskUrl(KioskEntity, TextEntity):
    _attr_icon = "mdi:web"
    _attr_native_max = 255
    _attr_pattern = r"https?://\S+"

    @property
    def native_value(self) -> str | None:
        return (self.coordinator.data or {}).get("url")

    async def async_set_value(self, value: str) -> None:
        await self.coordinator.send("loadUrl", value)
