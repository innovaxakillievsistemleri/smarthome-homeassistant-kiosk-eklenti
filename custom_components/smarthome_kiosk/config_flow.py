"""Kurulum: tabletin IP adresi, portu ve uygulamadaki uzaktan kontrol şifresi."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import KioskApi, KioskAuthError, KioskError
from .const import CONF_WEBHOOK_ID, DEFAULT_PORT, DOMAIN

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
        vol.Required(CONF_PASSWORD): str,
    }
)


class KioskConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _check(self, host: str, port: int, password: str) -> tuple[dict[str, Any] | None, str | None]:
        api = KioskApi(async_get_clientsession(self.hass), host, port, password)
        try:
            return await api.status(), None
        except KioskAuthError:
            return None, "invalid_auth"
        except KioskError:
            return None, "cannot_connect"

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            status, error = await self._check(host, user_input[CONF_PORT], user_input[CONF_PASSWORD])
            if error:
                errors["base"] = error
            else:
                await self.async_set_unique_id(status.get("deviceId") or f"{host}:{user_input[CONF_PORT]}")
                # Tablet IP'si değiştiyse mevcut kayıt güncellenir.
                self._abort_if_unique_id_configured(updates={CONF_HOST: host, CONF_PORT: user_input[CONF_PORT]})
                title = status.get("model") or host
                return self.async_create_entry(
                    title=title,
                    data={**user_input, CONF_HOST: host, CONF_WEBHOOK_ID: webhook.async_generate_id()},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            _, error = await self._check(entry.data[CONF_HOST], entry.data[CONF_PORT], user_input[CONF_PASSWORD])
            if error:
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            errors=errors,
        )
