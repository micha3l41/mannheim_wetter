"""Einrichtung über die Oberfläche."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from aiohttp import ClientError
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from yarl import URL

from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN, MAX_INTERVAL, MIN_INTERVAL
from .coordinator import async_fetch
from .parser import ParseError

URL_FIELD = TextSelector(TextSelectorConfig(type=TextSelectorType.URL))


def _normalize(text: str) -> str:
    """Adresse prüfen; ohne Angabe wird https angenommen."""
    text = text.strip()
    url = URL(text if "://" in text else f"https://{text}")
    if url.scheme not in ("http", "https") or not url.host:
        raise ValueError("Keine gültige Webadresse")
    return str(url)


async def _check(hass: HomeAssistant, text: str) -> tuple[str, dict[str, str]]:
    """Adresse abrufen; liefert die bereinigte Adresse und mögliche Fehler."""
    try:
        url = _normalize(text)
        await async_fetch(hass, url)
    except (ClientError, TimeoutError):
        return text, {"base": "cannot_connect"}
    except ParseError:
        return text, {"base": "invalid_page"}
    except ValueError:
        return text, {CONF_URL: "invalid_url"}
    return url, {}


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
    MINOR_VERSION = 2

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MannheimWetterOptionsFlow:
        return MannheimWetterOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url, errors = await _check(self.hass, user_input[CONF_URL])
            if not errors:
                return self.async_create_entry(
                    title="Mannheim-Wetter",
                    data={CONF_URL: url},
                    options={CONF_INTERVAL: user_input[CONF_INTERVAL]},
                )
        schema = vol.Schema({vol.Required(CONF_URL): URL_FIELD}).extend(
            _schema(DEFAULT_INTERVAL).schema
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Adresse nachträglich ändern."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            url, errors = await _check(self.hass, user_input[CONF_URL])
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_URL: url}
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_URL): URL_FIELD}),
                user_input or entry.data,
            ),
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
