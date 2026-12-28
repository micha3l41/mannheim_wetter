from datetime import timedelta

import pytest
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.mannheim_wetter.const import CARD_URL, DOMAIN
from custom_components.mannheim_wetter.parser import ParseError, _minutes, decode, parse
from custom_components.mannheim_wetter.sensor import SENSORS

from .page import RAW

URL = "https://wetter.example/"


@pytest.fixture(autouse=True)
def _on(enable_custom_integrations):
    yield


def test_parser():
    d = parse(decode(RAW))
    v = d.values
    assert {s.key for s in SENSORS} == set(v)
    assert not [k for k, x in v.items() if x is None]
    assert (
        v["temperatur"] == 4.6
        and v["temperatur_min"] == 4.5
        and v["temperatur_max"] == 8.9
        and v["temperatur_mittel"] == 7.2
    )
    assert (
        v["luftdruck"] == 1020
        and v["luftdruck_tendenz_3h"] == -0.6
        and v["luftdruck_tendenz_24h"] == 0
    )
    assert v["windboeen_max"] == 17.7 and d.attributes["windboeen_max"] == {
        "uhrzeit": "13:50",
        "beaufort": 3,
        "richtung": "W-SW",
    }
    assert v["messzeit"].isoformat() == "2026-12-27T21:50:00+01:00"
    assert (
        v["mondphase"] == -80
        and v["regentage_jahr"] == 271
        and v["regen_monat_vorjahr"] == 16.2
    )
    assert (
        v["sonnenschein_tag"] == 35
        and v["sonnenschein_1h"] == 0
        and v["schneefallgrenze"] == 680
    )


def test_edge():
    assert (
        _minutes("2 h 35 min") == 155
        and _minutes("2:35 h") == 155
        and _minutes("95 min.") == 95
    )
    with pytest.raises(ParseError):
        parse("<html>Wartung</html>")
    d = parse(decode(RAW.replace(b"4.6\xb0C", b"---\xb0C").replace(b"(-1h", b"(-2h")))
    assert d.values["temperatur"] is None and d.values["temperatur_min"] == 4.5
    assert d.values["messzeit"].utcoffset() == timedelta(hours=2)


async def test_ha(hass, aioclient_mock):
    aioclient_mock.get(URL, status=500)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], {"url": URL, "scan_interval_minutes": 10}
    )
    assert r["errors"] == {"base": "cannot_connect"}
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, content=RAW)
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], {"url": URL, "scan_interval_minutes": 10}
    )
    await hass.async_block_till_done()
    assert r["type"] == "create_entry"
    e = r["result"]
    st = hass.states.async_all("sensor")
    assert len(
        er.async_entries_for_config_entry(er.async_get(hass), e.entry_id)
    ) == len(SENSORS)
    assert len(st) == len(SENSORS) - 3
    assert not [s for s in st if s.state in ("unknown", "unavailable")]
    T = "sensor.mannheim_wetter_temperatur"
    assert hass.states.get(T).state == "4.6"
    for status, exp in ((503, "unavailable"), (200, "4.6")):
        aioclient_mock.clear_requests()
        aioclient_mock.get(URL, status=status, content=RAW)
        async_fire_time_changed(
            hass, dt_util.utcnow() + timedelta(minutes=11 if status == 503 else 25)
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert hass.states.get(T).state == exp
    r = await hass.config_entries.options.async_init(e.entry_id)
    await hass.config_entries.options.async_configure(
        r["flow_id"], {"scan_interval_minutes": 15}
    )
    await hass.async_block_till_done()
    assert e.runtime_data.update_interval == timedelta(minutes=15)
    assert await hass.config_entries.async_unload(e.entry_id)


async def test_card(hass, hass_client_no_auth):
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    urls = [u for u in hass.data[DATA_EXTRA_MODULE_URL].urls if CARD_URL in u]
    assert len(urls) == 1 and "?v=" in urls[0]
    client = await hass_client_no_auth()
    response = await client.get(urls[0])
    assert response.status == 200
    assert "javascript" in response.headers["Content-Type"]
    assert "mannheim-wetter-card" in await response.text()


async def test_url(hass, aioclient_mock):
    """Eingabe prüfen, Quelle anzeigen, Adresse später ändern."""
    aioclient_mock.get(URL, content=RAW)
    aioclient_mock.get("https://leer.example/", text="<html>Wartung</html>")
    aioclient_mock.get("http://neu.example/wetter.html", content=RAW)
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    for text, errors in (
        ("ftp://wetter.example", {"url": "invalid_url"}),
        ("https://", {"url": "invalid_url"}),
        ("leer.example", {"base": "invalid_page"}),
    ):
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"url": text, "scan_interval_minutes": 10}
        )
        assert flow["errors"] == errors, text
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"url": " wetter.example ", "scan_interval_minutes": 10}
    )
    await hass.async_block_till_done()
    entry = flow["result"]
    assert entry.data == {"url": URL.rstrip("/")}
    assert entry.options == {"scan_interval_minutes": 10}
    state = hass.states.get("sensor.mannheim_wetter_messzeitpunkt")
    assert state.attributes["attribution"] == "Daten von wetter.example"
    assert state.attributes["station"] == "Musterstadt"
    assert state.attributes["hoehe_m"] == 96

    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"url": "http://neu.example/wetter.html"}
    )
    await hass.async_block_till_done()
    assert flow["reason"] == "reconfigure_successful"
    state = hass.states.get("sensor.mannheim_wetter_temperatur")
    assert state.attributes["attribution"] == "Daten von neu.example"


@pytest.mark.parametrize("known", [True, False])
async def test_migration(hass, aioclient_mock, known):
    """Einträge von 1.0 und 1.1 übernehmen die Adresse vom Gerät."""
    aioclient_mock.get(URL, content=RAW)
    entry = MockConfigEntry(domain=DOMAIN, version=1, minor_version=1)
    entry.add_to_hass(hass)
    if known:
        dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, entry.entry_id)},
            configuration_url=URL,
            manufacturer="alt",
        )
    assert await hass.config_entries.async_setup(entry.entry_id) is known
    await hass.async_block_till_done()
    assert entry.minor_version == 2
    if known:
        assert entry.data == {"url": URL}
        (device,) = dr.async_entries_for_config_entry(
            dr.async_get(hass), entry.entry_id
        )
        assert device.manufacturer is None
        assert device.model == "Wetterstation Musterstadt"
    else:
        assert entry.state is ConfigEntryState.SETUP_ERROR
