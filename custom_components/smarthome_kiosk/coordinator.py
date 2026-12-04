"""Tabletin durumunu periyodik okur; webhook ile gelen anlık olayları da işler."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import KioskApi, KioskAuthError, KioskError
from .const import DOMAIN, MOTION_RESET_SECONDS, SCAN_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)


class KioskCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Durum verisi: screenOn, screensaver, brightness, url, batteryLevel, charging, motion..."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: KioskApi, webhook_url: str | None) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS),
        )
        self.api = api
        self.webhook_url = webhook_url
        self._motion = False
        self._cancel_motion = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data = await self.api.status()
        except KioskAuthError as err:
            raise ConfigEntryAuthFailed from err
        except KioskError as err:
            raise UpdateFailed(f"Tablete ulaşılamadı: {err}") from err
        # Tablet sıfırlandıysa ya da HA adresi değiştiyse webhook adresi yeniden yazılır.
        if self.webhook_url and data.get("webhookUrl") != self.webhook_url:
            try:
                await self.api.command("setWebhook", self.webhook_url)
            except KioskError:
                _LOGGER.debug("Webhook adresi tablete yazılamadı")
        data["motion"] = self._motion
        return data

    @callback
    def handle_push(self, payload: dict[str, Any]) -> None:
        """Webhook olayını mevcut veriye işler."""
        data = dict(self.data or {})
        for key in ("batteryLevel", "charging", "screenOn", "screensaver"):
            if key in payload:
                data[key] = payload[key]
        if payload.get("event") == "motion":
            self._motion = True
            if self._cancel_motion:
                self._cancel_motion()
            self._cancel_motion = async_call_later(self.hass, MOTION_RESET_SECONDS, self._reset_motion)
        data["motion"] = self._motion
        self.async_set_updated_data(data)

    @callback
    def cancel_timers(self) -> None:
        """Eklenti kaldırılırken bekleyen hareket zamanlayıcısını iptal eder."""
        if self._cancel_motion:
            self._cancel_motion()
            self._cancel_motion = None

    @callback
    def _reset_motion(self, _now) -> None:
        self._cancel_motion = None
        self._motion = False
        if self.data is not None:
            self.async_set_updated_data({**self.data, "motion": False})

    async def send(self, cmd: str, value: str | int | None = None) -> None:
        """Komutu gönderir ve durumu kısa süre içinde yeniler."""
        try:
            await self.api.command(cmd, value)
        except KioskError as err:
            raise HomeAssistantError(f"Komut gönderilemedi: {err}") from err
        await self.async_request_refresh()
