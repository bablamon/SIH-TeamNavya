"""Yatra fare calendar -> RawQuote. Pure function, no network.

Shape: {"ld": "<best date>", "la": "<best airline>", "lf": <best fare>,
        "day": {"2026-09-03": {"lf": 6179, "la": "6E"}, ...}}
One quote per departure date: the lowest fare Yatra sells that day, tagged with
the carrier offering it. No flight number, no base/tax split -- see client.py.
"""
from __future__ import annotations

from datetime import date

from ..core.http import payload_hash
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "yatra"
SOURCE_TYPE = "ota"


def parse(resp: dict, origin: str, destination: str, cabin: str = "economy") -> list[RawQuote]:
    utc, ist = capture_stamps()
    digest = payload_hash(resp)

    quotes: list[RawQuote] = []
    for day, cell in (resp.get("day") or {}).items():
        if not isinstance(cell, dict):
            continue
        fare = cell.get("lf")
        if not fare:
            continue
        try:
            travel = date.fromisoformat(day)
        except (TypeError, ValueError):
            continue
        quotes.append(RawQuote(
            source_id=SOURCE_ID, source_type=SOURCE_TYPE,
            captured_at_utc=utc, captured_at_ist=ist,
            origin_iata=origin, dest_iata=destination,
            requested_origin=origin, requested_dest=destination,
            travel_date=travel, advance_window_days=advance_window(travel, ist),
            carrier_code=cell.get("la") or "", flight_number="",
            departure_time_local=None, arrival_time_local=None, stops=None,
            cabin_class=cabin, fare_family=None,
            total_fare=float(fare),
            raw_payload_hash=digest,
        ))
    return quotes
