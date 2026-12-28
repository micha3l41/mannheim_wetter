"""Konstanten für Mannheim-Wetter."""

DOMAIN = "mannheim_wetter"

CARD_FILE = "mannheim-wetter-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILE}"

CONF_INTERVAL = "scan_interval_minutes"
DEFAULT_INTERVAL = 10
MIN_INTERVAL = 5
MAX_INTERVAL = 120
