"""HTTP client for the Life Receit printer firmware."""

from __future__ import annotations

import asyncio

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import MAX_CHUNK_CHARS
from .formatting import build_receipt, split_chunks

TIMEOUT = aiohttp.ClientTimeout(total=15)


class LifeReceitError(HomeAssistantError):
    """Base error."""


class CannotConnect(LifeReceitError):
    """Printer unreachable."""


class InvalidAuth(LifeReceitError):
    """API key rejected."""


class ApiDisabled(LifeReceitError):
    """No API key configured on the printer."""


async def async_post(hass: HomeAssistant, host: str, api_key: str, text: str) -> int:
    """POST text to the printer and return the HTTP status."""
    session = async_get_clientsession(hass)
    try:
        async with session.post(
            f"http://{host}/api/print",
            data=text.encode("utf-8"),
            headers={"X-API-Key": api_key, "Content-Type": "text/plain; charset=utf-8"},
            timeout=TIMEOUT,
        ) as resp:
            return resp.status
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise CannotConnect(f"Cannot reach printer at {host}") from err


async def async_validate(hass: HomeAssistant, host: str, api_key: str) -> None:
    """Check host and key without printing: an empty body returns 400 after the key is accepted."""
    status = await async_post(hass, host, api_key, "")
    if status == 400:
        return
    if status == 401:
        raise InvalidAuth
    if status == 403:
        raise ApiDisabled
    raise CannotConnect(f"Unexpected status {status}")


class LifeReceitClient:
    """Formats text for the paper width and sends it to the printer."""

    def __init__(self, hass: HomeAssistant, host: str, api_key: str, columns: int) -> None:
        self.hass = hass
        self.host = host
        self.api_key = api_key
        self.columns = columns
        self._lock = asyncio.Lock()

    async def async_print(
        self, message: str, title: str | None = None, columns: int | None = None
    ) -> None:
        text = build_receipt(message, title, columns or self.columns)
        if not text:
            raise LifeReceitError("Nothing to print")
        async with self._lock:
            for chunk in split_chunks(text, MAX_CHUNK_CHARS):
                status = await async_post(self.hass, self.host, self.api_key, chunk)
                if status == 401:
                    raise InvalidAuth("The printer rejected the API key")
                if status == 403:
                    raise ApiDisabled("The API is disabled on the printer (no key set)")
                if status != 200:
                    raise LifeReceitError(f"Printer returned HTTP {status}")
