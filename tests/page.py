"""Nachbau der Seite vom 27.12.2026, 21:50 (Struktur und Werte wie im Original)."""

G = '<tr><td width="22%" height="46"><font color="Gray"><b><nobr>{}</nobr></b></font></td>\r\n<td align="center"><img border="0" src="x.gif"></td>\r\n'


def stat(n, cur, mi, ma, av):
    s = (
        G.format(n)
        + f'<td colspan="3"><b><font size="1">aktuell</font></b><br><b><font size="5"><nobr>{cur}</nobr></font></b></td>\r\n'
    )
    for l, v in (("Min.", mi), ("Max.", ma)):
        if v:
            s += f'<td><font size="1"><b>{l}</b>({v[0]})<br></font><b><font size="4"><nobr>{v[1]}</nobr></font></b></td>\r\n'
    return (
        s
        + f'<td><font size="1"><b>Durchschnitt</b><br></font><b><font size="4"><nobr>{av}</nobr></font></b></td></tr>\r\n'
    )


def one(n, v):
    return (
        G.format(n) + f'<td colspan="7"><b><font size="5">{v}</font></b></td></tr>\r\n'
    )


def tab(n, rows):
    return (
        G.format(n)
        + '<td colspan="7">\r\n<table border="1">'
        + "".join(
            f'<tr><td>{a}</td>\r\n<td><img src="i.gif"></td>\r\n<td><b><font size="4">{b}</font></b></td></tr>'
            for a, b in rows
        )
        + "</table></td></tr>\r\n"
    )


B = '<font size="-4">({}Bft)</font>'
HTML = (
    '<!-- x -->\r\n<head><script>var a="<td>1</td>";</script></head><body><a>x</a></script><table>'
    '<tr><td colspan="9"><b>Wetterübersicht - Mannheim-Seckenheim &nbsp &nbsp 96 m über NN</b></td></tr>'
    + one("Datum", "Sonntag, 27. Dezember 2026")
    + one("Zeit", '21:50 <font size="3">(-1h \r\n        =UTC-Zeit)</font>')
    + one("Zustand", 'dunkel <font size="3">(0%)</font>')
    + stat(
        "Temperatur Außen mit Belüftung",
        "4.6°C",
        ("21:00", "4.5°C"),
        ("14:45", "8.9°C"),
        "7.2°C",
    )
    + stat("Temperatur 5cm", "3.9°C", ("17:35", "3.3°C"), ("22:00", "7.2°C"), "6.0°C")
    + stat("Temperatur -10cm", "5.6°C", ("20:25", "5.6°C"), ("22:00", "7.8°C"), "6.8°C")
    + stat("T- 2m passiv", "4.4°C", ("17:30", "4.4°C"), ("13:05", "8.9°C"), "7.3°C")
    + stat("Luftfeuchte Außen", "91%", ("14:35", "75%"), ("10:30", "93%"), "87%")
    + stat("Taupunkt", "3.3°C", ("18:00", "2.2°C"), ("23:00", "7.0°C"), "5.3°C")
    + G.format("Luftdruck")
    + '<td colspan="7"><table border="1">\r\n<td><b><font size="1">aktuell</font></b><br><b><font size="5"><nobr>1020.0hPa</nobr></font></b><br><img src="p_do.gif"><b><font size="4"><nobr> -0.6hPa/3h</nobr></font></b></td>\r\n<td><font size="1"><b>Min.</b>(23:10)<br></font><b><nobr>1019.4hPa</nobr></b></td>\r\n<td><font size="1"><b>Max.</b>(10:55)<br></font><b><nobr>1021.1hPa</nobr></b></td>\r\n<td><font size="1"><b>Durchschnitt</b><br></font><b>1020.2hPa</b></td></table>\r\n<table>\r\n'
    + "".join(
        f'<td align="center"><font size="3">{x}</font></td>\r\n'
        for x in ("-0.4hPa/1h", "-0.5hPa/2h", "-0.2hPa/6h", "-0.6hPa/12h", "0.0hPa/24h")
    )
    + "</table></td></tr>"
    + one("Persönliches Wohlbefinden", "keine Belastung (5)")
    + one("Wettervorhersage", "veränderlich")
    + one(
        "Wettervorhersage VantagePro",
        "Zunehmende Bewölkung mit wenig Temperaturänderung. ",
    )
    + one("Wolkenuntergrenze", '206m</font></b><font size="-2"> (= berechnet)')
    + stat("UV-Index", "0.0UV-I", None, ("12:30", "0.7UV-I"), "0.6UV-I")
    + stat("Solarstrahlung", "0W/m²", None, ("12:50", "156W/m²"), "55W/m²")
    + one("Evapotranspiration", "0.151mm")
    + stat("Windchill", "4.6°C", ("21:00", "4.5°C"), ("15:05", "8.9°C"), "7.2°C")
    + stat(
        "WindBöen",
        "0.0km/h " + B.format(0),
        None,
        ("13:50", "W-SW 17.7km/h " + B.format(3)),
        "3.3km/h " + B.format(1),
    )
    + stat(
        "Windgeschwindigkeit",
        "0.0km/h " + B.format(0),
        None,
        ("22:30", "S-SO 6.4km/h " + B.format(2)),
        "1.0km/h " + B.format(0),
    )
    + G.format("Windrichtung")
    + '<td><b><nobr>0° / N</nobr></b></td>\r\n<td><font size="1"><b>dominierend</b><br></font><b>SW</b></td></tr>'
    + one("Seegang", "  0 - glatte See")
    + stat("Blatt Feuchte 1", "2lf", ("22:00", "0lf"), ("04:15", "4lf"), "1lf")
    + tab(
        "Niederschlag",
        [
            ("letzte Std.", "0.0l/m²"),
            ("letzten 24 Std.", "0.0l/m²"),
            ("aktueller Tag", "0.0l/m²"),
            ("aktuelle Woche", "7.6l/m²"),
            ("aktueller Monat", "32.4l/m²"),
            ("letzter Monat", "56.0l/m²"),
            ("Dezember Vorjahr", "16.2l/m²"),
            ("aktuelles Jahr", "454.2l/m²"),
            ("Regen / Jahr", "271Tage"),
        ],
    )
    + tab(
        "Evatranspiration",
        [("Tag", "0.0l/m²"), ("Monat.", "0.0l/m²"), ("Jahr", "0.0l/m²")],
    )
    + tab(
        "Mond",
        [
            ("Alter des Mondes", "19 Tage, 2 Stunden, 49 Minuten"),
            ("Mondaufgang", "21:16"),
            ("Mondzenit", "03:27"),
            ("Monduntergang", "10:46"),
            (
                "Mondphase",
                '-80%</b> <br> <font size="-1">(0% \r\n = Neumond, 100% = Vollmond)',
            ),
            ("letztes Viertel", "20:00    30. Dezember 2026"),
            ("erstes Viertel", "21:35    15. Januar 2027"),
            ("n&auml;chster Vollmond", "13:18    22. Januar 2027"),
            ("n&auml;chster Neumond", "21:25    7. Januar 2027"),
        ],
    )
    + tab(
        "Sonne",
        [
            ("Sonnenaufgang gestern", "08:21    26. Dezember 2026"),
            ("Sonnenaufgang", "08:21"),
            ("Sonnenzenit", "12:26"),
            ("Sonnenuntergang", "16:32"),
            ("Sonnenaufgang morgen", "08:21    28. Dezember 2026"),
            ("Helligkeit", "- -  "),
            ("Sonnenschein", "35 min. seit 0:00 Uhr; Letzte h: 0min"),
            ("Solarstrahlung", "---W/m²"),
        ],
    )
    + '</table><p class="TabKopf">Schneefallgrenze: 680m, Schneeh&ouml;he: 0.0cm</p>\r\n<p>Wolkenuntergrenze: 206m, Sichtweite: dunkel !  -  5-10km</p></body>'
)
RAW = HTML.encode("cp1252")
