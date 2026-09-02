"""Air India -- Azure API Management gateway, airline-direct.

api.airindia.com sits behind Azure APIM and rejects anything without a
subscription key. The key is not a secret: Air India ships it to every browser
inside window.AI_WIDGET_CONFIG (base64 JSON, field `dxpApiSubKey`) on
www.airindia.com. We send the same value the public site sends.

One POST returns up to ~60 consecutive departure dates of lowest one-way fare
with base/tax/total. That covers every advance-purchase window (T+1 .. T+45)
in a single request per route -- 20 routes is 20 calls per snapshot, not 100.

Known limit: this is the fare-calendar service, so it gives the lowest
available fare per date and not per-flight rows. Per-flight availability lives
behind /cbiz-booking/v2/prime/auth/token, which currently rejects anonymous
callers (HTTP 400). Air India therefore feeds the airline-direct reference
series; per-flight detail for AI comes from the OTA adapters.
"""
from __future__ import annotations

from datetime import date

from ..core import http

SEARCH_URL = "https://api.airindia.com/airline-fares/v1/search"
CONFIG_URL = "https://www.airindia.com/in/en.html"  # where the key is published

# Published in Air India's own page config; refresh via refresh_subscription_key().
SUBSCRIPTION_KEY = "8ea658f3ac1e44cca129d7ed252d4c42"

CABINS = {"economy": "ECONOMY", "premium_economy": "PREMIUM_ECONOMY", "business": "BUSINESS", "first": "FIRST"}
MAX_RANGE = 60


def headers() -> dict:
    return {
        "Ocp-Apim-Subscription-Key": SUBSCRIPTION_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "origin": "https://www.airindia.com",
        "referer": "https://www.airindia.com/",
    }


def build_payload(origin: str, destination: str, start: date, range_days: int, cabin: str) -> dict:
    return {
        "classType": CABINS[cabin],
        "concessionType": None,
        "itinerary": {
            "origin": origin, "destination": destination,
            "departureDate": start.isoformat(), "returnDate": None,
            "originCountryCode": "IN",
        },
        "tripInfo": {"duration": None, "range": min(range_days, MAX_RANGE), "durationFlexibility": None},
    }


def fetch(origin: str, destination: str, start: date, range_days: int = MAX_RANGE,
          cabin: str = "economy") -> dict:
    """Lowest one-way fare for each departure date from `start` onward."""
    r = http.post_json(
        SEARCH_URL,
        build_payload(origin, destination, start, range_days, cabin),
        headers=headers(),
    )
    return r.json()


def refresh_subscription_key() -> str | None:
    """Re-read the key from Air India's published page config, in case it rotates."""
    import base64
    import json
    import re

    html = http.get(CONFIG_URL).text
    m = re.search(r'AI_WIDGET_CONFIG\s*=\s*["\']([A-Za-z0-9+/=]{200,})["\']', html)
    if not m:
        return None
    try:
        return json.loads(base64.b64decode(m.group(1))).get("dxpApiSubKey")
    except (ValueError, json.JSONDecodeError):
        return None
