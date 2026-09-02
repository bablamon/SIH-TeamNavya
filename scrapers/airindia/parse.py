"""Air India response -> RawQuote. Pure function, no network.

Shape: data.fares[] = {departureDate, totalPrice:{base, tax, total, currency}}
One quote per departure date: the lowest available one-way fare Air India sells
direct. No flight number, time or fare family -- see client.py for why.
"""
from __future__ import annotations

from datetime import date

from ..core.http import payload_hash
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "airindia"
SOURCE_TYPE = "airline"
CARRIER = "AI"


def _num(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse(resp: dict, origin: str, destination: str, cabin: str = "economy") -> list[RawQuote]:
    utc, ist = capture_stamps()
    digest = payload_hash(resp)

    quotes: list[RawQuote] = []
    for row in ((resp.get("data") or {}).get("fares") or []):
        if row.get("returnDate"):
            continue  # round-trip cell; we only track one-way
        try:
            travel = date.fromisoformat(row["departureDate"])
        except (KeyError, TypeError, ValueError):
            continue
        price = row.get("totalPrice") or {}
        total = _num(price.get("total"))
        if total is None:
            continue
        quotes.append(RawQuote(
            source_id=SOURCE_ID, source_type=SOURCE_TYPE,
            captured_at_utc=utc, captured_at_ist=ist,
            origin_iata=origin, dest_iata=destination,
            requested_origin=origin, requested_dest=destination,
            travel_date=travel, advance_window_days=advance_window(travel, ist),
            carrier_code=CARRIER, flight_number="",
            departure_time_local=None, arrival_time_local=None, stops=None,
            cabin_class=cabin, fare_family=None,
            total_fare=total,
            base_fare=_num(price.get("base")), taxes_total=_num(price.get("tax")),
            currency=price.get("currency") or "INR",
            raw_payload_hash=digest,
        ))
    return quotes
