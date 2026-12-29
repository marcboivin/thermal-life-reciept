"""Notify entity for Life Receit: works with notify.send_message."""

from __future__ import annotations

from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .client import LifeReceitClient
from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the notify entity."""
    async_add_entities([LifeReceitNotify(entry, hass.data[DOMAIN][entry.entry_id])])


class LifeReceitNotify(NotifyEntity):
    """Print a notification on the receipt printer."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, entry: ConfigEntry, client: LifeReceitClient) -> None:
        self._client = client
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Life Receit",
            manufacturer="DIY",
            model="ESP32-C3 + EM5820",
            configuration_url=f"http://{entry.data[CONF_HOST]}/admin",
        )

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        await self._client.async_print(message, title)
