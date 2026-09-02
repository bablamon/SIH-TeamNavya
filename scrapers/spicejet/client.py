"""SpiceJet -- Navitaire dotREZ. The one source that needs a real browser.

Endpoint and payload are fully known (captured off their own site):

    POST https://www.spicejet.com/api/v3/search/availability
    headers: authorization: <JWT from POST /api/v1/token with authorization:"null">,
             os: desktop, content-type: application/json
    body:    {"originStationCode":"DEL","destinationStationCode":"BOM",
              "onWardDate":"2026-09-03","currency":"INR",
              "pax":{"journeyClass":"ff","adult":1,"child":0,"infant":0,"srCitizen":0}}

The token call succeeds over plain curl_cffi. The availability call does not:
it returns a bare 9-byte `Forbidden` from their WAF for every attempt --
8 impersonation profiles (Safari/Chrome/Firefox/Edge/iOS/Android), a warmed
cookie session, and the byte-identical headers and body the browser sends.
The same request from WebKit succeeds, so the block is below the layer
curl_cffi can reach and there is nothing left to spoof.

So SpiceJet runs on rung 4: load their own deep link in a shared WebKit
instance and intercept the JSON the page fetches for itself. No clicking, no
selectors -- just a URL and a response filter, which is why it costs ~2s rather
than the 30s+ that UI-driving would. If their WAF ever relaxes, swap fetch()
back to http.post_json and delete this comment.
"""
from __future__ import annotations

from datetime import date

from ..core import browser

SEARCH_PATH = "/api/v3/search/availability"
DEEP_LINK = (
    "https://www.spicejet.com/search"
    "?from={origin}&to={destination}&tripType=1&departure={depart}"
    "&adult=1&child=0&srCitizen=0&infant=0&currency=INR&redirectTo=/"
)


def build_url(origin: str, destination: str, travel_date: date) -> str:
    return DEEP_LINK.format(origin=origin, destination=destination, depart=travel_date.isoformat())


def _has_fares(payload: dict) -> bool:
    """SpiceJet fires an empty prefetch on this endpoint before the real response."""
    return bool((payload.get("data") or {}).get("faresAvailable"))


def fetch(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    # cabin is accepted for interface parity; SpiceJet's deep link is economy-only.
    return browser.fetch_json(build_url(origin, destination, travel_date), SEARCH_PATH,
                              accept=_has_fares)
