# Mannheim-Wetter für Home Assistant

Liest die Messwerte der Wetterstation Mannheim-Seckenheim von
[aktuell.mannheim-wetter.info](https://aktuell.mannheim-wetter.info) und legt sie als Sensoren an.
Kein offizielles Angebot des Seitenbetreibers.

## Installation über HACS
1. HACS öffnen -> Menü oben rechts -> "Benutzerdefinierte Repositories".
2. `https://github.com/micha3l41/mannheim_wetter` eintragen, Typ "Integration".
3. "Mannheim-Wetter" suchen, herunterladen und Home Assistant neu starten.
4. Einstellungen -> Geräte & Dienste -> Integration hinzufügen -> "Mannheim-Wetter".

Wer die Integration schon von Hand kopiert hat, lädt sie einfach über HACS herunter. Die
Einrichtung bleibt erhalten.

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

Meldet pytest einen Fehler zu `habluetooth`, passt dessen Version nicht zum installierten Home
Assistant. Die passende Installation steht in `.github/workflows/validate.yml`.

Die Tests verwenden einen Nachbau der Seite vom 27.12.2026 und rufen die echte Seite nicht ab.

## Datenquelle
Alle Daten stammen von [mannheim-wetter.info](https://www.mannheim-wetter.info). Der Betreiber
verlangt beim Einbinden auf einer Homepage eine Quellenangabe und behält sich vor, die Übernahme
der Werte zu untersagen (siehe [Service-Seite](https://www.mannheim-wetter.info/xml/)).
