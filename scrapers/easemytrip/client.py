"""EaseMyTrip -- undocumented JSON search endpoint.

Reverse-engineered from Scripts/ApiCallLight_new.js: the Angular controller
calls httpPost_l('AirAvail_Lights', 'AirBus_New', $scope.AirReq) against
flightservice-node.easemytrip.com.

Rung 1 of the ladder: plain POST, no cookies, no session warm-up.
The TKN field is a search token the site mints via gi.easemytrip.com/etm/api/etoken/*,
but the endpoint does not validate it -- verified with both an empty and a junk
token. We send empty rather than mint one. If EMT starts enforcing it, the mint
chain is AES-128-CBC (key == IV == "hylW@zmEQdG@4Idr") over
"EMT|<apikey>|<ip>|<token>"; add it here, nothing else changes.
"""
from __future__ import annotations

import datetime
import uuid
from datetime import date

from ..core import http

SEARCH_URL = "https://flightservice-node.easemytrip.com/AirAvail_Lights/AirBus_New"
ORIGIN = "https://flight.easemytrip.com"

CABIN_CODES = {"economy": 0, "premium_economy": 1, "business": 2, "first": 3}


def build_payload(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    trace = str(uuid.uuid4())
    now = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    return {
        "org": origin, "dept": destination,
        "adt": "1", "chd": "0", "inf": "0",
        "queryname": trace, "TraceId": trace, "traceid": trace,
        "deptDT": travel_date.isoformat(), "arrDT": None,
        "userid": "", "IsDoubelSeat": False,
        "isDomestic": "true", "isOneway": True, "airline": "undefined",
        "VIP_CODE": "", "VIP_UNIQUE": "",
        "Cabin": CABIN_CODES[cabin], "currCode": "INR",
        "appType": 1, "isSingleView": False, "ResType": 2, "IsNBA": True,
        "CouponCode": "", "IsArmedForce": False, "AgentCode": "",
        "IsWLAPP": False, "IsFareFamily": False,
        "serviceid": "EMTSERVICE", "serviceDepatment": "",
        "IpAddress": "", "LoginKey": "", "UUID": "", "IsAds": False,
        "TKN": "", "requesttime": now, "tokenResponsetime": now,
    }


def fetch(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> dict:
    """Raw JSON response. Parsing lives in parse.py so it stays testable offline."""
    r = http.post_json(
        SEARCH_URL,
        build_payload(origin, destination, travel_date, cabin),
        headers={"content-type": "application/json", "origin": ORIGIN, "referer": ORIGIN + "/"},
    )
    return r.json()
