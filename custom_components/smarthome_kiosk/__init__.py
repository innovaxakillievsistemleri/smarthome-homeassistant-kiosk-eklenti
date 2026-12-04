"""SmartHome Kiosk: Android duvar tabletini Home Assistant'a bağlar."""

from __future__ import annotations

import logging

from aiohttp import web

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .api import KioskApi
from .const import CONF_WEBHOOK_ID, DOMAIN, EVENT_KIOSK
from .coordinator import KioskCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TEXT,
]

type KioskConfigEntry = ConfigEntry[KioskCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: KioskConfigEntry) -> bool:
    api = KioskApi(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data[CONF_PASSWORD],
    )

    webhook_id = entry.data[CONF_WEBHOOK_ID]
    try:
        # Tablet yerel ağda olduğu için HA'nın yerel adresi kullanılır.
        base = get_url(hass, allow_external=False, allow_cloud=False, prefer_external=False)
        webhook_url = f"{base}{webhook.async_generate_path(webhook_id)}"
    except NoURLAvailableError:
        _LOGGER.warning("HA'nın yerel adresi bulunamadı; tablet olayları (hareket, pil) anlık gelmeyecek")
        webhook_url = None

    coordinator = KioskCoordinator(hass, entry, api, webhook_url)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.cancel_timers)

    async def handle_webhook(hass: HomeAssistant, _webhook_id: str, request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except ValueError:
            return web.Response(status=400)
        if not isinstance(payload, dict):
            return web.Response(status=400)
        coordinator.handle_push(payload)
        hass.bus.async_fire(EVENT_KIOSK, {"device_id": entry.unique_id, **payload})
        return web.Response(status=200)

    webhook.async_register(
        hass, DOMAIN, entry.title, webhook_id, handle_webhook, local_only=True, allowed_methods=["POST"]
    )
    entry.async_on_unload(lambda: webhook.async_unregister(hass, webhook_id))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: KioskConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: KioskConfigEntry) -> None:
    """Eklenti kaldırılınca tabletin webhook adresi temizlenir."""
    api = KioskApi(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data[CONF_PASSWORD],
    )
    try:
        await api.command("setWebhook", "")
    except Exception:  # noqa: BLE001 - tablet kapalı olabilir, kaldırma yine de sürer
        pass
