"""EaseMyTrip response -> RawQuote. Pure function, no network. Golden-file testable.

Response shape (decoded from a live payload):
  j[0].s[]        itineraries
    .b[]          bounds; .b[i].FL = [leg indices into dctFltDtl]
    .TF           total fare, itinerary level
    .lstFr[]      fare families: .FN name, .BF base, .TTXMP tax, .TFRMP total
  dctFltDtl{idx}  leg detail: OG DT DTM ATM FN AC STP CB SA FCLS
  C{code}         carrier code -> airline name
  CFee            convenience fee, response level
"""
from __future__ import annotations

from datetime import date, datetime, time

from ..core.http import payload_hash
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "easemytrip"
SOURCE_TYPE = "ota"


def _hhmm(v) -> time | None:
    try:
        h, m = str(v).split(":")[:2]
        return time(int(h), int(m))
    except (ValueError, AttributeError):
        return None


def _num(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse(resp: dict, origin: str, destination: str, travel_date: date) -> list[RawQuote]:
    utc, ist = capture_stamps()
    window = advance_window(travel_date, ist)
    digest = payload_hash(resp)
    legs = resp.get("dctFltDtl") or {}
    conv_fee = _num(resp.get("CFee"))

    quotes: list[RawQuote] = []
    for journey in resp.get("j") or []:
        for itin in journey.get("s") or []:
            bounds = itin.get("b") or []
            if not bounds:
                continue
            leg_ids = [str(i) for b in bounds for i in (b.get("FL") or [])]
            detail = [legs[i] for i in leg_ids if i in legs]
            if not detail:
                continue
            first, last = detail[0], detail[-1]

            common = dict(
                source_id=SOURCE_ID, source_type=SOURCE_TYPE,
                captured_at_utc=utc, captured_at_ist=ist,
                origin_iata=first.get("OG") or origin,
                dest_iata=last.get("DT") or destination,
                requested_origin=origin, requested_dest=destination,
                travel_date=travel_date, advance_window_days=window,
                carrier_code=first.get("AC") or "",
                flight_number="/".join(f"{d.get('AC','')}-{d.get('FN','')}" for d in detail),
                departure_time_local=_hhmm(first.get("DTM")),
                arrival_time_local=_hhmm(last.get("ATM")),
                stops=len(detail) - 1,
                cabin_class=(first.get("CB") or "ECONOMY").lower(),
                seats_available=int(first["SA"]) if str(first.get("SA", "")).isdigit() else None,
                convenience_fee=conv_fee,
                raw_payload_hash=digest,
            )

            # One quote per fare family -- fare_family is part of the index stratum,
            # so families must never be blended into a single price.
            families = itin.get("lstFr") or []
            if families:
                for fam in families:
                    total = _num(fam.get("TFRMP")) or _num(fam.get("TF"))
                    if total is None:
                        continue
                    quotes.append(RawQuote(
                        **common,
                        fare_family=fam.get("FN"),
                        base_fare=_num(fam.get("BF")),
                        taxes_total=_num(fam.get("TTXMP")),
                        total_fare=total,
                    ))
            else:
                total = _num(itin.get("TF"))
                if total is not None:
                    quotes.append(RawQuote(**common, fare_family=None, total_fare=total))
    return quotes
