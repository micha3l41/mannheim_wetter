"""Einrichtung über die Oberfläche."""

from __future__ import annotations

from typing import Any

from aiohttp import ClientError
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN, MAX_INTERVAL, MIN_INTERVAL
from .coordinator import async_fetch
from .parser import ParseError


def _schema(interval: int) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_INTERVAL, default=interval): vol.All(
                NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_INTERVAL,
                        max=MAX_INTERVAL,
                        step=1,
                        unit_of_measurement="min",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Coerce(int),
            )
        }
    )


class MannheimWetterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Einrichtungsdialog."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MannheimWetterOptionsFlow:
        return MannheimWetterOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await async_fetch(self.hass)
            except (ClientError, TimeoutError):
                errors["base"] = "cannot_connect"
            except ParseError:
                errors["base"] = "invalid_page"
            else:
                return self.async_create_entry(
                    title="Mannheim-Wetter", data={}, options=user_input
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_schema((user_input or {}).get(CONF_INTERVAL, DEFAULT_INTERVAL)),
            errors=errors,
        )


class MannheimWetterOptionsFlow(OptionsFlowWithReload):
    """Abrufintervall nachträglich ändern."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(
                self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
            ),
        )
