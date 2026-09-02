"""ixigo SSE events -> RawQuote. Pure function, no network.

Shape:
  event.data.flightJourneys[].flightFare[]
    .flightDetails[0]   origin/destination/departureTime/arrivalTime/stop/airlineCode
    .fares[]            .fareDetails.displayFare, .fareType, .fareDisplayText
                        .fareMetadata[0].seatRemaining / .cabinClass
ixigo publishes only the all-in displayFare -- there is no base/tax split in
the payload, so base_fare and taxes_total stay None for this source.
"""
from __future__ import annotations

from datetime import date, datetime, time

from ..core.http import payload_hash
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "ixigo"
SOURCE_TYPE = "ota"


def _hhmm(v) -> time | None:
    try:
        h, m = str(v).split(":")[:2]
        return time(int(h), int(m))
    except (ValueError, AttributeError):
        return None


def _flight_numbers(detail: dict) -> str:
    carrier = detail.get("airlineCode") or ""
    raw = (detail.get("subHeaderTextWeb") or "").replace(" ", "")
    nums = [n for n in raw.split(",") if n]
    if not nums:
        return carrier
    out = []
    for n in nums:
        out.append(n if "-" in n else (f"{n[:2]}-{n[2:]}" if n[:2].isalnum() and len(n) > 2 else n))
    return "/".join(out)


def parse(events: list[dict], origin: str, destination: str, travel_date: date) -> list[RawQuote]:
    utc, ist = capture_stamps()
    window = advance_window(travel_date, ist)
    digest = payload_hash(events)

    quotes: list[RawQuote] = []
    for ev in events:
        for journey in ((ev.get("data") or {}).get("flightJourneys") or []):
            for opt in journey.get("flightFare") or []:
                details = opt.get("flightDetails") or []
                if not details:
                    continue
                d = details[0]
                common = dict(
                    source_id=SOURCE_ID, source_type=SOURCE_TYPE,
                    captured_at_utc=utc, captured_at_ist=ist,
                    origin_iata=d.get("origin") or origin,
                    dest_iata=d.get("destination") or destination,
                    requested_origin=origin, requested_dest=destination,
                    travel_date=travel_date, advance_window_days=window,
                    carrier_code=d.get("airlineCode") or "",
                    flight_number=_flight_numbers(d),
                    departure_time_local=_hhmm(d.get("departureTime")),
                    arrival_time_local=_hhmm(d.get("arrivalTime")),
                    stops=d.get("stop") if d.get("stop") is not None else 0,
                    raw_payload_hash=digest,
                )
                for fare in opt.get("fares") or []:
                    total = (fare.get("fareDetails") or {}).get("displayFare")
                    if total is None:
                        continue
                    meta = (fare.get("fareMetadata") or [{}])[0]
                    quotes.append(RawQuote(
                        **common,
                        cabin_class=(meta.get("cabinClass") or "economy").lower(),
                        fare_family=fare.get("fareDisplayText") or fare.get("fareType"),
                        total_fare=float(total),
                        seats_available=meta.get("seatRemaining"),
                    ))
    return quotes
