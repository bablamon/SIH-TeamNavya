"""Akasa Air -- Navitaire dotREZ behind their own IBE gateway.

Two calls, both plain HTTP:
  1. POST /api/ibe/token/generateToken  {"deviceType":"WEB","bookingType":"BOOKING","userType":"LOGIN"}
  2. POST /api/ibe/availability/search  with the token

Two details that cost real time to find, captured off their own site:
  * the token goes in `Authorization` RAW -- NOT `Bearer <token>`. Sending Bearer
    returns 401, and reusing a token returns 406 "Token decryption failed", so a
    fresh token is minted per search.
  * `productClasses` / `fareTypes` are string arrays (["NB","LB","EC","AV"] and
    ["NB","LB","R","V"]). Sending the numeric enums their bundle appears to use
    returns a bare 400.

Akasa is the only source that itemises statutory charges (UDF, DUDF, ASF, plus
CUTE/RCS/WFE and GST as a separate Tax line), so it is the reference for the
tax-decomposition columns every other source lumps together.
"""
from __future__ import annotations

from datetime import date

from ..core import http

BASE = "https://prod-bl.qp.akasaair.com"
TOKEN_URL = f"{BASE}/api/ibe/token/generateToken"
SEARCH_URL = f"{BASE}/api/ibe/availability/search"
ORIGIN = "https://www.akasaair.com"

CABIN_PRODUCT_CLASSES = {"economy": ["NB", "LB", "EC", "AV"]}
FARE_TYPES = ["NB", "LB", "R", "V"]


def _base_headers() -> dict:
    return {"content-type": "application/json", "accept": "application/json",
            "origin": ORIGIN, "referer": ORIGIN + "/"}


def mint_token() -> str:
    r = http.post_json(TOKEN_URL,
                       {"deviceType": "WEB", "bookingType": "BOOKING", "userType": "LOGIN"},
                       headers=_base_headers())
    return r.json()["data"]["token"]


def build_payload(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    return {
        "criteria": [{
            "stations": {"originStationCodes": [origin], "destinationStationCodes": [destination],
                         "searchDestinationMacs": True, "searchOriginMacs": True},
            "dates": {"beginDate": f"{travel_date.isoformat()}T00:00:00"},
            "filters": {"compressionType": 1, "maxConnections": 8,
                        "productClasses": CABIN_PRODUCT_CLASSES[cabin], "fareTypes": FARE_TYPES},
        }],
        "passengers": {"types": [{"type": "ADT", "count": 1}], "residentCountry": ""},
        "codes": {"currencyCode": "INR", "promotionCode": ""},
        "offerCode": None, "numberOfFaresPerJourney": 10, "taxesAndFees": 1,
    }


def fetch(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    headers = {**_base_headers(), "authorization": mint_token()}  # raw token, not Bearer
    r = http.post_json(SEARCH_URL, build_payload(origin, destination, travel_date, cabin),
                       headers=headers)
    return r.json()
