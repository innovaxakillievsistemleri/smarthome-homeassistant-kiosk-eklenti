"""Tabletteki uygulamanın yerel HTTP API'si için istemci."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp


class KioskError(Exception):
    """Tablete ulaşılamadı ya da beklenmeyen yanıt geldi."""


class KioskAuthError(KioskError):
    """Şifre yanlış."""


class KioskApi:
    """GET /api/status ve GET /api/command uçlarını çağırır."""

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int, password: str) -> None:
        self._session = session
        self._base = f"http://{host}:{port}"
        self._headers = {"Authorization": f"Bearer {password}"}

    async def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        try:
            async with asyncio.timeout(10):
                resp = await self._session.get(f"{self._base}{path}", params=params, headers=self._headers)
                if resp.status == 401:
                    raise KioskAuthError("unauthorized")
                if resp.status != 200:
                    raise KioskError(f"HTTP {resp.status}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KioskError(str(err)) from err

    async def status(self) -> dict[str, Any]:
        return await self._get("/api/status")

    async def command(self, cmd: str, value: str | int | None = None) -> None:
        params = {"cmd": cmd}
        if value is not None:
            params["value"] = str(value)
        await self._get("/api/command", params)
