# Mannheim-Wetter für Home Assistant

Liest die Messwerte von der HTML-Seite einer Wetterstation, legt 93 Sensoren an und bringt eine
animierte Dashboard-Karte mit. Die Adresse der Seite gibst du bei der Einrichtung an.

![Vorschau der Karte bei Nacht, Sommertag, Dämmerung und Regen, mit Testwerten](docs/vorschau.jpg)

## Installation über HACS
1. HACS öffnen -> Menü oben rechts -> "Benutzerdefinierte Repositories".
2. `https://github.com/micha3l41/mannheim_wetter` eintragen, Typ "Integration".
3. "Mannheim-Wetter" suchen, herunterladen und Home Assistant neu starten.
4. Einstellungen -> Geräte & Dienste -> Integration hinzufügen -> "Mannheim-Wetter".
5. Adresse der Wetterseite eintragen. Die Integration prüft sofort, ob sie dort Messwerte findet.

Wer die Integration schon von Hand kopiert hat, lädt sie einfach über HACS herunter. Die
Einrichtung bleibt erhalten.

## Adresse der Wetterseite
Ändern lässt sie sich über das Menü der Integration -> "Neu konfigurieren". Sensoren und Verlauf
bleiben erhalten. Beim Update von 1.0 oder 1.1 wird die bisherige Adresse übernommen.

Gelesen werden Seiten mit einer deutschen Wertetabelle, deren Zeilen eine graue Beschriftung wie
"Temperatur Außen mit Belüftung", "Luftdruck" oder "Niederschlag" tragen. Seiten mit anderem Aufbau
werden bei der Einrichtung abgelehnt.

## Dashboard (ab 1.1.0)
Die Karte "Mannheim-Wetter" ist enthalten und wird automatisch geladen, eine Ressource muss nicht
eingetragen werden.
1. Ein neues, leeres Dashboard anlegen.
2. Bearbeiten -> Menü oben rechts -> Raw-Konfigurationseditor.
3. Inhalt von `examples/dashboard.yaml` einfügen und speichern.

In ein vorhandenes Dashboard passt die Karte auch einzeln:

    type: custom:mannheim-wetter-card
    theme: auto                        # auto (nach Sonnenstand), hell oder dunkel
    prefix: sensor.mannheim_wetter_    # nur bei umbenannten Sensoren nötig

Wer die Karte vorher von Hand nach `/config/www/` kopiert hat, löscht dort die Datei und den Eintrag
unter Einstellungen -> Dashboards -> Ressourcen. Erscheint "Custom element doesn't exist", die Seite
neu laden, in der App den Frontend-Cache zurücksetzen.

Die Bewölkung in der Szene ist geschätzt: bei höher stehender Sonne aus dem Sonnenschein der letzten
Stunde, sonst aus der Vorhersage der Station.

## Sensoren
- Temperaturen (Außen, 5 cm, -10 cm, 2 m passiv), Luftfeuchte, Taupunkt, Windchill
- Luftdruck mit Tendenzen über 1, 2, 3, 6, 12 und 24 Stunden
- Wind, Böen, Windrichtung, UV-Index, Solarstrahlung, Blattfeuchte
- Niederschlag, Schneehöhe, Schneefallgrenze, Wolkenuntergrenze, Sichtweite
- Sonnenschein, Sonnen- und Mondzeiten, Mondphase (Wert mit Vorzeichen wie auf der Seite)
- Zustand, Vorhersage, Wohlbefinden, Seegang, Messzeitpunkt

Minimum, Maximum und Mittel gelten für die letzten 24 Stunden, nicht für den Kalendertag. Die
Uhrzeit von Minimum und Maximum steht als Attribut am Sensor.

"Evapotranspiration Tag/Monat/Jahr" sind ab Werk deaktiviert, weil die Seite dort nur 0,0 zeigte.

## Abruf
Standard sind 10 Minuten, einstellbar von 5 bis 120 Minuten in den Optionen der Integration.
- "nicht verfügbar": Die Seite ist nicht erreichbar oder enthält keine Messwerte.
- "unbekannt": Nur dieser eine Wert fehlt auf der Seite.

## Entwicklung
    pip install -r requirements_test.txt
    pytest

Meldet pytest einen Fehler zu `habluetooth` oder `hass_frontend`, passt die Version nicht zum installierten Home
Assistant. Die passende Installation steht in `.github/workflows/validate.yml`.

Die Tests verwenden einen Nachbau der Seite vom 27.12.2026 und rufen die echte Seite nicht ab.

## Schrift
Die Karte enthält die Schrift Sofia Sans Semi Condensed unter der SIL Open Font License 1.1, siehe
`custom_components/mannheim_wetter/www/OFL.txt`.

## Nutzung der Daten
Die Messwerte gehören dem Betreiber der eingetragenen Seite. Beachte dessen Nutzungsbedingungen und
nenne die Quelle, wenn du die Werte veröffentlichst. Den Namen der Seite zeigt jeder Sensor im
Attribut "attribution".

## Lizenz
MIT, siehe `LICENSE`. Die eingebettete Schrift steht unter der SIL Open Font License 1.1.
