"""Konstanten für Mannheim-Wetter."""

DOMAIN = "mannheim_wetter"
URL = "https://aktuell.mannheim-wetter.info/"
ATTRIBUTION = "Daten von mannheim-wetter.info"

CARD_FILE = "mannheim-wetter-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILE}"

CONF_INTERVAL = "scan_interval_minutes"
# Der Betreiber nennt für seine Daten einen Takt von 10 Minuten.
DEFAULT_INTERVAL = 10
MIN_INTERVAL = 5
MAX_INTERVAL = 120
