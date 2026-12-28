"""Mannheim-Wetter: Messwerte von der HTML-Seite einer Wetterstation."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CARD_FILE, CARD_URL, DOMAIN
from .coordinator import MannheimWetterConfigEntry, MannheimWetterCoordinator

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Dashboard-Karte ausliefern und im Frontend laden."""
    integration = await async_get_integration(hass, DOMAIN)
    path = Path(__file__).parent / "www" / CARD_FILE
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(path), True)]
    )
    # Die Version in der Adresse sorgt nach Updates für eine frische Kopie
    add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    return True


async def async_migrate_entry(
    hass: HomeAssistant, entry: MannheimWetterConfigEntry
) -> bool:
    """Bis 1.1 war die Adresse fest eingebaut, seit 1.2 steht sie im Eintrag."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        data = dict(entry.data)
        # Die bisherige Adresse steht noch am Gerät
        registry = dr.async_get(hass)
        for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
            if CONF_URL not in data and device.configuration_url:
                data[CONF_URL] = device.configuration_url
        hass.config_entries.async_update_entry(entry, data=data, minor_version=2)
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: MannheimWetterConfigEntry
) -> bool:
    """Eintrag einrichten."""
    if not entry.data.get(CONF_URL):
        raise ConfigEntryError(
            "Keine Adresse hinterlegt. Bitte über das Menü der Integration "
            "„Neu konfigurieren“ wählen und die Adresse der Wetterseite eintragen."
        )
    coordinator = MannheimWetterCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: MannheimWetterConfigEntry
) -> bool:
    """Eintrag entladen."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
