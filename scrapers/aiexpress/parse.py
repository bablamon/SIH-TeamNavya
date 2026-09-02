"""Air India Express response -> RawQuote. Pure function, no network.

Shape: {"lowFares":[{"date","price","taxesAndFees","available","noFlights","soldOut"}]}
One quote per departure date. `noFlights` days are dropped (no service); `soldOut`
days are kept and flagged, because a sold-out cell is real information about
inventory, not a collection failure.
"""
from __future__ import annotations

from datetime import date, datetime

from ..core.http import payload_hash
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "aiexpress"
SOURCE_TYPE = "airline"
CARRIER = "IX"


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse(resp: dict, origin: str, destination: str, cabin: str = "economy") -> list[RawQuote]:
    utc, ist = capture_stamps()
    digest = payload_hash(resp)

    quotes: list[RawQuote] = []
    for row in resp.get("lowFares") or []:
        if row.get("noFlights"):
            continue  # the carrier does not serve this sector that day
        raw_date = row.get("date")
        try:
            travel = datetime.fromisoformat(raw_date).date()
        except (TypeError, ValueError):
            continue
        total = _num(row.get("price"))
        if total is None or total <= 0:
            continue
        tax = _num(row.get("taxesAndFees"))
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
            base_fare=(total - tax) if tax is not None else None,
            taxes_total=tax,
            seats_available=row.get("available"),
            is_sold_out=bool(row.get("soldOut")),
            raw_payload_hash=digest,
        ))
    return quotes
