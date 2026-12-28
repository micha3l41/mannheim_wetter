"""Sensoren für Mannheim-Wetter."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass as DC
from homeassistant.components.sensor import SensorEntity
from homeassistant.components.sensor import SensorEntityDescription as Desc
from homeassistant.components.sensor import SensorStateClass as SC
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    UV_INDEX,
    UnitOfIrradiance,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from yarl import URL

from .const import DOMAIN
from .coordinator import MannheimWetterConfigEntry, MannheimWetterCoordinator

PARALLEL_UPDATES = 0
MAX_STATE_LENGTH = 255

C = UnitOfTemperature.CELSIUS
KMH = UnitOfSpeed.KILOMETERS_PER_HOUR
HPA = UnitOfPressure.HPA
MM = UnitOfPrecipitationDepth.MILLIMETERS  # 1 l/m² = 1 mm

# Schlüssel, Name, Einheit, Geräteklasse, Nachkommastellen, Symbol, hat Minimum
_STATS = (
    ("temperatur", "Temperatur", C, DC.TEMPERATURE, 1, None, True),
    ("temperatur_5cm", "Temperatur 5 cm", C, DC.TEMPERATURE, 1, None, True),
    ("temperatur_boden_10cm", "Temperatur -10 cm", C, DC.TEMPERATURE, 1, None, True),
    ("temperatur_2m_passiv", "Temperatur 2 m passiv", C, DC.TEMPERATURE, 1, None, True),
    ("luftfeuchte", "Luftfeuchte", PERCENTAGE, DC.HUMIDITY, 0, None, True),
    ("taupunkt", "Taupunkt", C, DC.TEMPERATURE, 1, None, True),
    ("luftdruck", "Luftdruck", HPA, DC.ATMOSPHERIC_PRESSURE, 1, None, True),
    ("uv_index", "UV-Index", UV_INDEX, None, 1, "mdi:sun-wireless", False),
    ("solarstrahlung", "Solarstrahlung", UnitOfIrradiance.WATTS_PER_SQUARE_METER,
     DC.IRRADIANCE, 0, None, False),
    ("windchill", "Windchill", C, DC.TEMPERATURE, 1, None, True),
    ("windboeen", "Windböen", KMH, DC.WIND_SPEED, 1, "mdi:weather-windy-variant", False),
    ("wind", "Windgeschwindigkeit", KMH, DC.WIND_SPEED, 1, None, False),
    ("blattfeuchte", "Blattfeuchte", None, None, 0, "mdi:leaf", True),
)


def _stats() -> list[Desc]:
    result = []
    for key, name, unit, device_class, digits, icon, has_min in _STATS:
        for suffix, label, state_class in (
            ("", "", SC.MEASUREMENT),
            ("_min", " Minimum 24 h", None),
            ("_max", " Maximum 24 h", None),
            ("_mittel", " Mittel 24 h", None),
        ):
            if suffix == "_min" and not has_min:
                continue
            result.append(
                Desc(
                    key=key + suffix,
                    name=name + label,
                    native_unit_of_measurement=unit,
                    device_class=device_class,
                    state_class=state_class,
                    suggested_display_precision=digits,
                    icon=icon,
                )
            )
    return result


def _rain(key: str, name: str, state_class: SC | None) -> Desc:
    return Desc(
        key=key,
        name=name,
        native_unit_of_measurement=MM,
        device_class=DC.PRECIPITATION,
        state_class=state_class,
        suggested_display_precision=1,
    )


def _time(key: str, name: str, icon: str) -> Desc:
    return Desc(key=key, name=name, device_class=DC.TIMESTAMP, icon=icon)


def _text(key: str, name: str, icon: str) -> Desc:
    return Desc(key=key, name=name, icon=icon)


SENSORS: tuple[Desc, ...] = (
    *_stats(),
    *(
        Desc(
            key=f"luftdruck_tendenz_{hours}h",
            name=f"Luftdrucktendenz {hours} h",
            native_unit_of_measurement=HPA,
            state_class=SC.MEASUREMENT,
            suggested_display_precision=1,
            icon="mdi:trending-up",
        )
        for hours in (1, 2, 3, 6, 12, 24)
    ),
    Desc(
        key="windrichtung",
        name="Windrichtung",
        native_unit_of_measurement=DEGREE,
        device_class=DC.WIND_DIRECTION,
        state_class=SC.MEASUREMENT_ANGLE,
        suggested_display_precision=0,
    ),
    _text("windrichtung_dominierend", "Windrichtung dominierend", "mdi:compass-outline"),
    _rain("regen_1h", "Niederschlag letzte Stunde", SC.MEASUREMENT),
    _rain("regen_24h", "Niederschlag letzte 24 h", SC.MEASUREMENT),
    _rain("regen_tag", "Niederschlag heute", SC.TOTAL_INCREASING),
    _rain("regen_woche", "Niederschlag Woche", SC.TOTAL_INCREASING),
    _rain("regen_monat", "Niederschlag Monat", SC.TOTAL_INCREASING),
    _rain("regen_letzter_monat", "Niederschlag letzter Monat", None),
    _rain("regen_monat_vorjahr", "Niederschlag gleicher Monat Vorjahr", None),
    _rain("regen_jahr", "Niederschlag Jahr", SC.TOTAL_INCREASING),
    Desc(
        key="regentage_jahr",
        name="Regentage Jahr",
        native_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=0,
        icon="mdi:weather-rainy",
    ),
    Desc(
        key="evapotranspiration",
        name="Evapotranspiration",
        native_unit_of_measurement=MM,
        suggested_display_precision=3,
        icon="mdi:water-sync",
    ),
    # Dieser zweite Block der Seite steht durchgehend auf 0.0
    *(
        Desc(
            key=key,
            name=name,
            native_unit_of_measurement=MM,
            suggested_display_precision=1,
            icon="mdi:water-sync",
            entity_registry_enabled_default=False,
        )
        for key, name in (
            ("et_tag", "Evapotranspiration Tag"),
            ("et_monat", "Evapotranspiration Monat"),
            ("et_jahr", "Evapotranspiration Jahr"),
        )
    ),
    Desc(
        key="wolkenuntergrenze",
        name="Wolkenuntergrenze",
        native_unit_of_measurement=UnitOfLength.METERS,
        device_class=DC.DISTANCE,
        state_class=SC.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:cloud-arrow-up-outline",
    ),
    Desc(
        key="schneefallgrenze",
        name="Schneefallgrenze",
        native_unit_of_measurement=UnitOfLength.METERS,
        device_class=DC.DISTANCE,
        state_class=SC.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:snowflake-variant",
    ),
    Desc(
        key="schneehoehe",
        name="Schneehöhe",
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        device_class=DC.DISTANCE,
        state_class=SC.MEASUREMENT,
        suggested_display_precision=1,
        icon="mdi:snowflake",
    ),
    _text("sichtweite", "Sichtweite", "mdi:eye"),
    _text("zustand", "Zustand", "mdi:theme-light-dark"),
    _text("wohlbefinden", "Persönliches Wohlbefinden", "mdi:account-heart"),
    _text("vorhersage", "Vorhersage", "mdi:weather-partly-cloudy"),
    _text("vorhersage_vantagepro", "Vorhersage VantagePro", "mdi:text-box-outline"),
    _text("seegang", "Seegang", "mdi:waves"),
    _time("sonnenaufgang", "Sonnenaufgang", "mdi:weather-sunset-up"),
    _time("sonnenzenit", "Sonnenzenit", "mdi:weather-sunny"),
    _time("sonnenuntergang", "Sonnenuntergang", "mdi:weather-sunset-down"),
    Desc(
        key="sonnenschein_tag",
        name="Sonnenschein heute",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=DC.DURATION,
        state_class=SC.TOTAL_INCREASING,
        icon="mdi:weather-sunny",
    ),
    Desc(
        key="sonnenschein_1h",
        name="Sonnenschein letzte Stunde",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=DC.DURATION,
        state_class=SC.MEASUREMENT,
        icon="mdi:weather-sunny",
    ),
    Desc(
        key="mondalter",
        name="Mondalter",
        native_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=1,
        icon="mdi:moon-waning-crescent",
    ),
    Desc(
        key="mondphase",
        name="Mondphase",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        icon="mdi:moon-waning-gibbous",
    ),
    _time("mondaufgang", "Mondaufgang", "mdi:weather-moonset-up"),
    _time("mondzenit", "Mondzenit", "mdi:weather-night"),
    _time("monduntergang", "Monduntergang", "mdi:weather-moonset-down"),
    _time("vollmond", "Nächster Vollmond", "mdi:moon-full"),
    _time("neumond", "Nächster Neumond", "mdi:moon-new"),
    _time("erstes_viertel", "Erstes Viertel", "mdi:moon-first-quarter"),
    _time("letztes_viertel", "Letztes Viertel", "mdi:moon-last-quarter"),
    _time("messzeit", "Messzeitpunkt", "mdi:clock-outline"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MannheimWetterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Sensoren anlegen."""
    async_add_entities(
        MannheimWetterSensor(entry.runtime_data, description)
        for description in SENSORS
    )


class MannheimWetterSensor(CoordinatorEntity[MannheimWetterCoordinator], SensorEntity):
    """Ein einzelner Wert der Seite."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: MannheimWetterCoordinator, description: Desc
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_attribution = f"Daten von {URL(coordinator.url).host}"
        station = coordinator.data.attributes.get("messzeit", {}).get("station")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Mannheim-Wetter",
            manufacturer=None,
            model=f"Wetterstation {station}" if station else "Wetterstation",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=coordinator.url,
        )

    @property
    def native_value(self) -> Any:
        """Wert; None (unbekannt), wenn die Seite ihn nicht liefert."""
        value = self.coordinator.data.values.get(self.entity_description.key)
        if isinstance(value, str) and len(value) > MAX_STATE_LENGTH:
            return value[: MAX_STATE_LENGTH - 1] + "…"
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Uhrzeit, Windrichtung usw. sowie ungekürzter langer Text."""
        key = self.entity_description.key
        attributes = dict(self.coordinator.data.attributes.get(key, {}))
        value = self.coordinator.data.values.get(key)
        if isinstance(value, str) and len(value) > MAX_STATE_LENGTH:
            attributes["volltext"] = value
        return attributes or None
