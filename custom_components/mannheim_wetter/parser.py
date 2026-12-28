"""Liest die Messwerte aus der HTML-Seite einer Wetterstation.

Ohne Home-Assistant-Abhängigkeiten. Jede Hauptzeile der Seite beginnt mit
einer Zelle in grauer Schrift (Beschriftung). Alle folgenden Zellen gehören
bis zur nächsten grauen Beschriftung zu diesem Abschnitt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from typing import Any
from zoneinfo import ZoneInfo

BERLIN = ZoneInfo("Europe/Berlin")

MONTHS = {
    name: number
    for number, name in enumerate(
        (
            "januar", "februar", "märz", "april", "mai", "juni", "juli",
            "august", "september", "oktober", "november", "dezember",
        ),
        start=1,
    )
}

# Abschnitt auf der Seite -> Schlüssel; mit aktuell/Min./Max./Durchschnitt
STAT_SECTIONS = {
    "temperatur außen mit belüftung": "temperatur",
    "temperatur 5cm": "temperatur_5cm",
    "temperatur -10cm": "temperatur_boden_10cm",
    "t- 2m passiv": "temperatur_2m_passiv",
    "luftfeuchte außen": "luftfeuchte",
    "taupunkt": "taupunkt",
    "luftdruck": "luftdruck",
    "uv-index": "uv_index",
    "solarstrahlung": "solarstrahlung",
    "windchill": "windchill",
    "windböen": "windboeen",
    "windgeschwindigkeit": "wind",
    "blatt feuchte 1": "blattfeuchte",
}

STAT_PREFIXES = {
    "aktuell": "",
    "min.": "_min",
    "max.": "_max",
    "durchschnitt": "_mittel",
}

RAIN = {
    "letzte std.": "regen_1h",
    "letzten 24 std.": "regen_24h",
    "aktueller tag": "regen_tag",
    "aktuelle woche": "regen_woche",
    "aktueller monat": "regen_monat",
    "letzter monat": "regen_letzter_monat",
    "aktuelles jahr": "regen_jahr",
    "regen / jahr": "regentage_jahr",
}

NUMBER = re.compile(r"[-+]?\d+(?:[.,]\d+)?")
CLOCK = re.compile(r"\b(\d{1,2}):(\d{2})\b")
DATE = re.compile(r"(\d{1,2})\.\s*([A-Za-zäÄ]+)\s+(\d{4})")
TREND = re.compile(r"([-+]?\d+(?:[.,]\d+)?)\s*hPa/(\d+)h")
BEAUFORT = re.compile(r"\((\d+)\s*Bft\)")


class ParseError(ValueError):
    """Die Seite enthält nicht die erwartete Wettertabelle."""


@dataclass
class WeatherData:
    """Werte und Zusatzangaben, jeweils nach Schlüssel."""

    values: dict[str, Any] = field(default_factory=dict)
    attributes: dict[str, dict[str, Any]] = field(default_factory=dict)


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cells: list[list[Any]] = []  # [Textteile, ist Beschriftung]
        self.text: list[str] = []
        self._in_cell = False
        self._skip = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self._skip = True
        elif tag == "td":
            self.cells.append([[], False])
            self._in_cell = True
        elif tag in ("br", "p", "tr", "div"):
            self.handle_data(" ")
        elif tag == "font" and self._in_cell:
            if (dict(attrs).get("color") or "").lower() == "gray":
                self.cells[-1][1] = True

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = False
        elif tag == "td":
            self._in_cell = False
        if tag in ("td", "p", "div"):
            self.text.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        self.text.append(data)
        if self._in_cell:
            self.cells[-1][0].append(data)


def decode(raw: bytes) -> str:
    """Die Seite ist ISO-8859-1, nennt den Zeichensatz aber fehlerhaft."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def _clean(text: str) -> str:
    return " ".join(text.split())


def _number(text: str | None) -> float | None:
    match = NUMBER.search(text or "")
    return float(match[0].replace(",", ".")) if match else None


def _clock(text: str | None) -> time | None:
    match = CLOCK.search(text or "")
    if not match or int(match[1]) > 23 or int(match[2]) > 59:
        return None
    return time(int(match[1]), int(match[2]))


def _date(text: str | None) -> date | None:
    match = DATE.search(text or "")
    if not match or (month := MONTHS.get(match[2].lower())) is None:
        return None
    try:
        return date(int(match[3]), month, int(match[1]))
    except ValueError:
        return None


def _moment(text: str | None, default_day: date | None) -> datetime | None:
    clock = _clock(text)
    day = _date(text) or default_day
    if clock is None or day is None:
        return None
    return datetime.combine(day, clock, BERLIN)


def _minutes(text: str | None) -> int | None:
    """'35 min.', '2 h 35 min' oder '2:35 h' in Minuten."""
    if not text:
        return None
    if match := re.search(r"(\d+):(\d{2})\s*(?:h|std)", text, re.I):
        return int(match[1]) * 60 + int(match[2])
    match = re.search(
        r"(?:(\d+)\s*(?:h|std)[a-z.]*\s*(?:,|und)?\s*)?(\d+)\s*min", text, re.I
    )
    return int(match[1] or 0) * 60 + int(match[2]) if match else None


def _sections(cells: list[list[Any]]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    for parts, is_label in cells:
        text = _clean("".join(parts))
        if not text:
            continue
        if is_label:
            current = sections.setdefault(text.lower(), [])
        elif current is not None:
            current.append(text)
    return sections


def _after(cells: list[str], label: str) -> str | None:
    """Zelle direkt nach der Beschriftung."""
    for index, cell in enumerate(cells[:-1]):
        if cell.lower() == label:
            return cells[index + 1]
    return None


def _parse_stats(key: str, cells: list[str], data: WeatherData) -> None:
    for cell in cells:
        for prefix, suffix in STAT_PREFIXES.items():
            if not cell.lower().startswith(prefix):
                continue
            rest = cell[len(prefix):].strip()
            attributes: dict[str, Any] = {}
            if match := re.match(r"\((\d{1,2}:\d{2})\)\s*", rest):
                attributes["uhrzeit"] = match[1]
                rest = rest[match.end():]
            if key in ("wind", "windboeen"):
                if match := BEAUFORT.search(rest):
                    attributes["beaufort"] = int(match[1])
                # "W-SW 17.7km/h": Richtung vor dem Zahlenwert
                if match := re.match(r"([NOSWE]+(?:-[NOSWE]+)*)\s+", rest):
                    attributes["richtung"] = match[1]
                    rest = rest[match.end():]
            data.values[key + suffix] = _number(rest)
            if attributes:
                data.attributes[key + suffix] = attributes
            break


def parse(html: str) -> WeatherData:
    """Alle Werte der Seite auslesen."""
    parser = _PageParser()
    parser.feed(html)
    parser.close()
    sections = _sections(parser.cells)
    data = WeatherData()
    values = data.values

    def first(name: str) -> str | None:
        cells = sections.get(name)
        return cells[0] if cells else None

    for name, key in STAT_SECTIONS.items():
        _parse_stats(key, sections.get(name, []), data)

    if not any(value is not None for value in values.values()):
        raise ParseError("Keine Messwerte in der Seite gefunden")

    # Messzeitpunkt; der Abstand zu UTC steht als "(-1h =UTC-Zeit)" dabei
    day = _date(first("datum"))
    zeit = first("zeit")
    values["messzeit"] = None
    if day and (clock := _clock(zeit)):
        offset = re.search(r"\(([-+]?)(\d+)h\s*=\s*UTC", zeit or "")
        tz = BERLIN
        if offset:
            hours = int(offset[2]) * (1 if offset[1] == "-" else -1)
            tz = timezone(timedelta(hours=hours))
        values["messzeit"] = datetime.combine(day, clock, tz)

    # Luftdrucktendenzen
    for cell in sections.get("luftdruck", []):
        for match in TREND.finditer(cell):
            values[f"luftdruck_tendenz_{match[2]}h"] = float(
                match[1].replace(",", ".")
            )

    # Texte mit Klammerzusatz
    for name, key, attribute in (
        ("zustand", "zustand", "prozent"),
        ("persönliches wohlbefinden", "wohlbefinden", "stufe"),
    ):
        text = first(name)
        if text and (match := re.search(r"\s*\((-?\d+)\s*%?\)$", text)):
            data.attributes[key] = {attribute: int(match[1])}
            text = text[: match.start()]
        values[key] = text or None

    values["vorhersage"] = first("wettervorhersage")
    values["vorhersage_vantagepro"] = first("wettervorhersage vantagepro")
    values["seegang"] = first("seegang")
    values["wolkenuntergrenze"] = _number(first("wolkenuntergrenze"))
    values["evapotranspiration"] = _number(first("evapotranspiration"))

    # Windrichtung: "0° / N" und "dominierend SW"
    for cell in sections.get("windrichtung", []):
        if match := re.match(r"(\d+)\s*°\s*(?:/\s*(\S+))?", cell):
            values["windrichtung"] = float(match[1])
            if match[2]:
                data.attributes["windrichtung"] = {"richtung": match[2]}
        elif cell.lower().startswith("dominierend"):
            values["windrichtung_dominierend"] = cell[11:].strip() or None

    rain = sections.get("niederschlag", [])
    for label, key in RAIN.items():
        values[key] = _number(_after(rain, label))
    for index, cell in enumerate(rain[:-1]):
        if cell.lower().endswith("vorjahr"):  # z. B. "Dezember Vorjahr"
            values["regen_monat_vorjahr"] = _number(rain[index + 1])

    evapo = sections.get("evatranspiration", [])  # Schreibweise der Seite
    for label, key in (("tag", "et_tag"), ("monat.", "et_monat"), ("jahr", "et_jahr")):
        values[key] = _number(_after(evapo, label))

    moon = sections.get("mond", [])
    values["mondalter"] = None
    if match := re.search(
        r"(\d+)\s*Tage?(?:,\s*(\d+)\s*Stunden?)?(?:,\s*(\d+)\s*Minuten?)?",
        _after(moon, "alter des mondes") or "",
    ):
        values["mondalter"] = round(
            int(match[1]) + int(match[2] or 0) / 24 + int(match[3] or 0) / 1440, 2
        )
    values["mondphase"] = _number(_after(moon, "mondphase"))
    for label, key in (
        ("mondaufgang", "mondaufgang"),
        ("mondzenit", "mondzenit"),
        ("monduntergang", "monduntergang"),
        ("letztes viertel", "letztes_viertel"),
        ("erstes viertel", "erstes_viertel"),
        ("nächster vollmond", "vollmond"),
        ("nächster neumond", "neumond"),
    ):
        values[key] = _moment(_after(moon, label), day)

    sun = sections.get("sonne", [])
    for label, key in (
        ("sonnenaufgang", "sonnenaufgang"),
        ("sonnenzenit", "sonnenzenit"),
        ("sonnenuntergang", "sonnenuntergang"),
    ):
        values[key] = _moment(_after(sun, label), day)
    # "35 min. seit 0:00 Uhr; Letzte h: 0min"
    today, _, last_hour = (_after(sun, "sonnenschein") or "").partition(";")
    values["sonnenschein_tag"] = _minutes(today.partition("seit")[0])
    values["sonnenschein_1h"] = _minutes(last_hour.partition(":")[2])

    # Freitext über und unter der Tabelle
    text = "\n".join(_clean(line) for line in "".join(parser.text).split("\n"))
    for key, pattern in (
        ("schneefallgrenze", r"Schneefallgrenze:\s*([-\d.,]+)\s*m"),
        ("schneehoehe", r"Schneehöhe:\s*([-\d.,]+)\s*cm"),
    ):
        match = re.search(pattern, text)
        values[key] = _number(match[1]) if match else None
    # "Wetterübersicht - Musterstadt 96 m über NN"
    if match := re.search(r"Wetterübersicht\s*-\s*([^\n]+?)\s+(\d+)\s*m über", text):
        data.attributes["messzeit"] = {"station": match[1], "hoehe_m": int(match[2])}
    match = re.search(r"Sichtweite:\s*([^\n]+)", text)
    values["sichtweite"] = match[1].strip() if match else None

    return data
