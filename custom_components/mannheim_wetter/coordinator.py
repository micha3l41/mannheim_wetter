"""Abruf der Wetterseite."""

from __future__ import annotations

import logging
from datetime import timedelta

from aiohttp import ClientError, ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN
from .parser import ParseError, WeatherData, decode, parse

_LOGGER = logging.getLogger(__name__)

type MannheimWetterConfigEntry = ConfigEntry[MannheimWetterCoordinator]


async def async_fetch(hass: HomeAssistant, url: str) -> WeatherData:
    """Seite laden und auswerten."""
    session = async_get_clientsession(hass)
    async with session.get(url, timeout=ClientTimeout(total=30)) as response:
        response.raise_for_status()
        raw = await response.read()
    return parse(decode(raw))


class MannheimWetterCoordinator(DataUpdateCoordinator[WeatherData]):
    """Ein Abruf für alle Sensoren."""

    config_entry: MannheimWetterConfigEntry

    def __init__(self, hass: HomeAssistant, entry: MannheimWetterConfigEntry) -> None:
        self.url: str = entry.data[CONF_URL]
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                minutes=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
            ),
        )

    async def _async_update_data(self) -> WeatherData:
        try:
            return await async_fetch(self.hass, self.url)
        except (ClientError, TimeoutError) as err:
            raise UpdateFailed(f"Seite nicht erreichbar: {err}") from err
        except ParseError as err:
            raise UpdateFailed(f"Seite nicht lesbar: {err}") from err
