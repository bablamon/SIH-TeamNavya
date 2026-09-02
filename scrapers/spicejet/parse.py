"""SpiceJet response -> RawQuote. Pure function, no network.

Linkage (Navitaire dotREZ, same family as Akasa):
  data.trips[].journeysAvailable[]
    .designator            origin/destination/departure/arrival (ISO local)
    .segments[].identifier carrierCode + flight number
    .stops
    .fares{key}            .availableCount, .fareCode, .classOfService
  data.faresAvailable{key}.passengerFares[].serviceCharges[]
    type 0 -> base fare, type 5 -> GST, type 4 -> fees (UDF / ASF / RCS / TRF / YQ / AAT)
"""
from __future__ import annotations

from datetime import date, datetime, time

from ..core.http import payload_hash
from ..core.navitaire import split_charges
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "spicejet"
SOURCE_TYPE = "airline"
CARRIER = "SG"

FARE_TYPES = {0}   # FarePrice
TAX_TYPES = {5}    # Tax (GST)


def _t(iso: str | None) -> time | None:
    try:
        return datetime.fromisoformat(iso).time()
    except (TypeError, ValueError):
        return None


def parse(resp: dict, origin: str, destination: str, travel_date: date,
          cabin: str = "economy") -> list[RawQuote]:
    utc, ist = capture_stamps()
    window = advance_window(travel_date, ist)
    digest = payload_hash(resp)
    data = resp.get("data") or {}
    fares_avail = data.get("faresAvailable") or {}

    quotes: list[RawQuote] = []
    for trip in data.get("trips") or []:
        for j in trip.get("journeysAvailable") or []:
            desig = j.get("designator") or {}
            segs = j.get("segments") or []
            ident = [(s.get("identifier") or {}) for s in segs]
            common = dict(
                source_id=SOURCE_ID, source_type=SOURCE_TYPE,
                captured_at_utc=utc, captured_at_ist=ist,
                origin_iata=desig.get("origin") or origin,
                dest_iata=desig.get("destination") or destination,
                requested_origin=origin, requested_dest=destination,
                travel_date=travel_date, advance_window_days=window,
                carrier_code=(ident[0].get("carrierCode") if ident else CARRIER) or CARRIER,
                flight_number="/".join(
                    f"{i.get('carrierCode', CARRIER)}-{i.get('identifier', '')}" for i in ident),
                departure_time_local=_t(desig.get("departure")),
                arrival_time_local=_t(desig.get("arrival")),
                stops=j.get("stops") if j.get("stops") is not None else max(len(segs) - 1, 0),
                cabin_class=cabin,
                raw_payload_hash=digest,
            )
            for key, ref in (j.get("fares") or {}).items():
                fv = fares_avail.get(key)
                if not fv:
                    continue
                p = split_charges(fv, fare_types=FARE_TYPES, tax_types=TAX_TYPES)
                total = round(sum(p.values()), 2)
                if total <= 0:
                    continue
                seats = ref.get("availableCount")
                quotes.append(RawQuote(
                    **common,
                    fare_family=fv.get("productClass") or ref.get("fareCode"),
                    total_fare=total,
                    base_fare=round(p["base"], 2),
                    taxes_total=round(total - p["base"], 2),
                    udf=round(p["udf"], 2) or None,
                    security_fee=round(p["security"], 2) or None,
                    gst=round(p["gst"], 2) or None,
                    seats_available=seats,
                    is_sold_out=(seats == 0),
                ))
    return quotes
