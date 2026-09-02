"""Cleartrip -- undocumented JSON search endpoint.

Captured from the results page: the SPA issues a plain GET to
/flight/search/v2 with every parameter in the query string. Akamai fronts
cleartrip.com (there is an /akam/ pixel and a sensor path on the HTML page)
but it does not gate this endpoint -- a cold request with no cookies returns
the full ~2MB payload. Rung 1 of the ladder.

If Akamai ever starts gating it, warm a Session on https://www.cleartrip.com/flights
first and reuse it; that was verified to work too and costs one extra GET.
"""
from __future__ import annotations

from datetime import date

from ..core import http

SEARCH_URL = "https://www.cleartrip.com/flight/search/v2"
ORIGIN = "https://www.cleartrip.com"

CABINS = {"economy": "Economy", "premium_economy": "Premium Economy", "business": "Business", "first": "First"}


def build_params(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    return {
        "from": origin, "source_header": origin,
        "to": destination, "destination_header": destination,
        "depart_date": travel_date.strftime("%d/%m/%Y"),
        "class": CABINS[cabin],
        "adults": 1, "childs": 0, "infants": 0,
        "mobileApp": "true", "intl": "n", "responseType": "jsonV3",
        "source": "DESKTOP", "utm_currency": "INR",
        "return_date": "", "carrier": "", "cfw": "false",
        "multiFare": "true", "isFFSC": "true",
        "trafficSource": "", "utmCustom": "",
        "filterVersion": "v2", "isWP": "true",
    }


def fetch(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    r = http.get(
        SEARCH_URL,
        params=build_params(origin, destination, travel_date, cabin),
        headers={"accept": "application/json", "referer": ORIGIN + "/flights/results"},
    )
    return r.json()
