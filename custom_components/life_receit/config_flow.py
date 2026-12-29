"""Config flow for Life Receit."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_API_KEY, CONF_HOST
from homeassistant.core import callback

from .client import ApiDisabled, CannotConnect, InvalidAuth, async_validate
from .const import CONF_COLUMNS, DEFAULT_COLUMNS, DOMAIN, MAX_COLUMNS, MIN_COLUMNS


class LifeReceitConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the setup UI."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip().removeprefix("http://").rstrip("/")
            await self.async_set_unique_id(host.lower())
            self._abort_if_unique_id_configured()
            try:
                await async_validate(self.hass, host, user_input[CONF_API_KEY])
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except ApiDisabled:
                errors["base"] = "api_disabled"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"Life Receit ({host})",
                    data={CONF_HOST: host, CONF_API_KEY: user_input[CONF_API_KEY]},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "receipt.local")): str,
                    vol.Required(CONF_API_KEY): str,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return LifeReceitOptionsFlow()


class LifeReceitOptionsFlow(OptionsFlow):
    """Printer width option."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_COLUMNS,
                        default=self.config_entry.options.get(CONF_COLUMNS, DEFAULT_COLUMNS),
                    ): vol.All(vol.Coerce(int), vol.Range(min=MIN_COLUMNS, max=MAX_COLUMNS))
                }
            ),
        )
