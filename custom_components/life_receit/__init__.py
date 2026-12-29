"""The Life Receit integration."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, CONF_HOST, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
import homeassistant.helpers.config_validation as cv

from .client import LifeReceitClient
from .const import (
    ATTR_COLUMNS,
    ATTR_ENTRY_ID,
    ATTR_MESSAGE,
    ATTR_TITLE,
    CONF_COLUMNS,
    DEFAULT_COLUMNS,
    DOMAIN,
    MAX_COLUMNS,
    MIN_COLUMNS,
    SERVICE_PRINT,
)

PLATFORMS = [Platform.NOTIFY]

PRINT_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_MESSAGE): cv.string,
        vol.Optional(ATTR_TITLE): cv.string,
        vol.Optional(ATTR_COLUMNS): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_COLUMNS, max=MAX_COLUMNS)
        ),
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a printer from a config entry."""
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = LifeReceitClient(
        hass,
        entry.data[CONF_HOST],
        entry.data[CONF_API_KEY],
        entry.options.get(CONF_COLUMNS, DEFAULT_COLUMNS),
    )

    if not hass.services.has_service(DOMAIN, SERVICE_PRINT):

        async def _handle_print(call: ServiceCall) -> None:
            clients: dict[str, LifeReceitClient] = hass.data.get(DOMAIN, {})
            entry_id = call.data.get(ATTR_ENTRY_ID)
            if entry_id:
                client = clients.get(entry_id)
            else:
                client = next(iter(clients.values()), None)
            if client is None:
                raise HomeAssistantError("No Life Receit printer is configured")
            await client.async_print(
                call.data[ATTR_MESSAGE],
                call.data.get(ATTR_TITLE),
                call.data.get(ATTR_COLUMNS),
            )

        hass.services.async_register(DOMAIN, SERVICE_PRINT, _handle_print, PRINT_SCHEMA)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, SERVICE_PRINT)
    return unloaded
