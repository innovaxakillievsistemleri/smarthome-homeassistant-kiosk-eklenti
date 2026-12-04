"""Ortak varlık tabanı: hepsi aynı cihaza bağlanır."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from homeassistant.const import CONF_PORT

from .const import DOMAIN
from .coordinator import KioskCoordinator


class KioskEntity(CoordinatorEntity[KioskCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: KioskCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_translation_key = key
        data = coordinator.data or {}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name=entry.title,
            manufacturer="Innovax",
            model=data.get("model"),
            sw_version=data.get("appVersion"),
            configuration_url=f"http://{data.get('ip')}:{entry.data[CONF_PORT]}/api/status" if data.get("ip") else None,
        )
