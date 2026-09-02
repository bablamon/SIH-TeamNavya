"""Yatra -- daily lowest-fare calendar, raw HTTP.

Yatra's per-flight search is an async two-step behind Akamai:
`/air-service/dom2/cache?msid=<uuid>` returns only a `{searchId, msid, isCached}`
handshake, then `/air-service/dom2/poll?polling_id=<msid>_QPAPI` streams results
(a WebKit session did pull 225 flights / 828 KB from it once). Raw HTTP gets an
Akamai "Challenge Validation" interstitial, and after repeated hits Yatra stopped
completing the search for this IP at all -- the poll went silent and the results
page rendered no fares. That is the site declining, so the poll path is not used.

What still answers cleanly over plain HTTP is their fare-calendar service, which
is what this adapter uses:

    GET flight.yatra.com/lowest-fare-service/dom2/get-fare
        ?origin=&destination=&from=DD-MM-YYYY&to=DD-MM-YYYY&tripType=O&src=B2C

`src=B2C` is mandatory (omitting it returns "src parameter is mandatory").
One call covers a date range, so like Air India a single request serves every
advance-purchase window.

Known limit: this returns the lowest fare per day and the airline offering it --
no flight number, no base/tax split. Inside a browser session the same endpoint
also returns a per-airline `af: {SG: {tf, bf}}` breakdown, but no query parameter
tried unlocks that outside one, so it is not relied on here.
"""
from __future__ import annotations

from datetime import date, timedelta

from ..core import http

SEARCH_URL = "https://flight.yatra.com/lowest-fare-service/dom2/get-fare"
ORIGIN = "https://flight.yatra.com"
MAX_RANGE = 60


def _fmt(d: date) -> str:
    return d.strftime("%d-%m-%Y")


def build_params(origin: str, destination: str, start: date, range_days: int) -> dict:
    return {
        "origin": origin, "destination": destination,
        "from": _fmt(start), "to": _fmt(start + timedelta(days=min(range_days, MAX_RANGE))),
        "tripType": "O", "src": "B2C",
    }


def fetch(origin: str, destination: str, start: date, range_days: int = MAX_RANGE,
          cabin: str = "economy") -> dict:
    r = http.get(SEARCH_URL, params=build_params(origin, destination, start, range_days),
                 headers={"accept": "application/json, text/plain, */*",
                          "referer": ORIGIN + "/air-search-ui/dom2/trigger", "origin": ORIGIN})
    body = r.json()
    if isinstance(body, str):  # the service double-encodes its JSON
        import json
        body = json.loads(body)
    return body
