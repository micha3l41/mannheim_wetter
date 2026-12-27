"""Abruf der Wetterseite."""

from __future__ import annotations

from datetime import timedelta
import logging

from aiohttp import ClientError, ClientTimeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN, URL
from .parser import ParseError, WeatherData, decode, parse

_LOGGER = logging.getLogger(__name__)

type MannheimWetterConfigEntry = ConfigEntry[MannheimWetterCoordinator]


async def async_fetch(hass: HomeAssistant) -> WeatherData:
    """Seite laden und auswerten."""
    session = async_get_clientsession(hass)
    async with session.get(URL, timeout=ClientTimeout(total=30)) as response:
        response.raise_for_status()
        raw = await response.read()
    return parse(decode(raw))


class MannheimWetterCoordinator(DataUpdateCoordinator[WeatherData]):
    """Ein Abruf für alle Sensoren."""

    config_entry: MannheimWetterConfigEntry

    def __init__(self, hass: HomeAssistant, entry: MannheimWetterConfigEntry) -> None:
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
            return await async_fetch(self.hass)
        except (ClientError, TimeoutError) as err:
            raise UpdateFailed(f"Seite nicht erreichbar: {err}") from err
        except ParseError as err:
            raise UpdateFailed(f"Seite nicht lesbar: {err}") from err
