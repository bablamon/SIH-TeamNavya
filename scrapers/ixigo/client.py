"""ixigo -- undocumented SSE search endpoint.

Captured from the results SPA. Auth is a static client key shipped in ixigo's
own web bundle (apiKey / ixiSrc / clientId), not a per-session token, so there
is nothing to mint: send the same constants the website sends. deviceId and
uuid are an arbitrary 20-hex-char client id; we generate one per process so
requests look like a single returning browser rather than a fresh device each
time. Rung 1 of the ladder.

Response is text/event-stream, one JSON object per `data:` line.
"""
from __future__ import annotations

import json
import secrets
from datetime import date

from ..core import http

SEARCH_URL = "https://www.ixigo.com/flights/v2/search/stream"
ORIGIN = "https://www.ixigo.com"

# Static credentials lifted from ixigo's public web bundle.
API_KEY = "ixiweb!2$"
CLIENT = "ixiweb"
WEBAPP_VERSION = "2.78.1"

CABINS = {"economy": "e", "premium_economy": "pe", "business": "b", "first": "f"}

_DEVICE_ID = secrets.token_hex(10)


def headers() -> dict:
    return {
        "apiKey": API_KEY, "ixiSrc": CLIENT, "clientId": CLIENT, "appVersion": "2",
        "x-request-webappversion": WEBAPP_VERSION,
        "deviceId": _DEVICE_ID, "uuid": _DEVICE_ID,
        "content-type": "application/json; charset=UTF-8",
        "accept": "*/*", "referer": ORIGIN + "/search/result/flight",
    }


def build_params(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    return {
        "origin": origin, "destination": destination,
        "leave": travel_date.strftime("%d%m%Y"), "return": "",
        "adults": 1, "children": 0, "infants": 0,
        "class": CABINS[cabin],
        "airlineFareType": "REGULAR", "version": "2.0", "searchSrc": "Search Form",
    }


def parse_sse(text: str) -> list[dict]:
    events = []
    for line in text.splitlines():
        if line.startswith("data:"):
            try:
                events.append(json.loads(line[5:]))
            except json.JSONDecodeError:
                continue  # keep-alive / partial frame
    return events


def fetch(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> list[dict]:
    r = http.get(
        SEARCH_URL,
        params=build_params(origin, destination, travel_date, cabin),
        headers=headers(),
    )
    return parse_sse(r.text)
