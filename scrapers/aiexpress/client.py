"""Air India Express -- Azure APIM, raw HTTP.

api.airindiaexpress.com sits behind Azure API Management. The subscription key is
not a secret: their own site sends it on every call, and it works from anything.
Recovered by watching the homepage's own requests
(`ocp-apim-subscription-key` + `client-id: AIRASIA-WEB-APP`).

    POST /b2c-flightsearch/v2/lowFares
    {"origin":"BLR","destination":"BOM","departureDate":"2026-09-03","currencyCode":"INR"}

Returns ~31 consecutive dates of lowest fare with the tax split, seats left, and
explicit soldOut / noFlights flags -- so like Air India and Yatra, one request
covers every advance-purchase window.

Note the verb: GET on this path returns 404, POST works. Their per-flight endpoint
is `POST /b2c-flightsearch/v4/fsa`, which answers 401 `ERR_010 Invalid token` --
it needs a bearer token from `/aai-authentication/v2/auth/token` on top of the
APIM key. Their flight-search widget could not be driven to emit that call (the
only text-matchable "Search" control on the page is the header's site search, and
the flight submit is not reachable by text or class), so the per-flight path is
left alone. The calendar endpoint needs no bearer at all.

The soldOut / noFlights flags are worth keeping: they mark cells that are missing
because inventory is gone rather than because collection failed, which is exactly
the distinction the index's missing-data handling depends on.
"""
from __future__ import annotations

from datetime import date

from ..core import http

SEARCH_URL = "https://api.airindiaexpress.com/b2c-flightsearch/v2/lowFares"
ORIGIN = "https://www.airindiaexpress.com"

SUBSCRIPTION_KEY = "fe65ec9eec2445d9802be1d6c0295158"
CLIENT_ID = "AIRASIA-WEB-APP"
WINDOW_DAYS = 31  # what the service returns per call


def headers() -> dict:
    return {
        "ocp-apim-subscription-key": SUBSCRIPTION_KEY,
        "client-id": CLIENT_ID,
        "accept": "application/json",
        "content-type": "application/json",
        "origin": ORIGIN, "referer": ORIGIN + "/",
    }


def build_payload(origin: str, destination: str, start: date) -> dict:
    return {"origin": origin, "destination": destination,
            "departureDate": start.isoformat(), "currencyCode": "INR"}


def fetch(origin: str, destination: str, start: date, range_days: int = WINDOW_DAYS,
          cabin: str = "economy") -> dict:
    """Lowest fare per departure date, from `start` forward (~31 days)."""
    r = http.post_json(SEARCH_URL, build_payload(origin, destination, start), headers=headers())
    return r.json()
