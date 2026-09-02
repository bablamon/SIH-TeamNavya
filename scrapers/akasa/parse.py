"""Akasa response -> RawQuote. Pure function, no network.

Linkage:
  data.results[0].trips[].journeysAvailableByMarket[] = {key:"DEL|BOM", value:[journey]}
    journey.designator            origin/destination/departure/arrival (ISO local)
    journey.segments[].identifier carrierCode + flight number
    journey.stops / flightType
    journey.fares[].fareAvailabilityKey -> data.faresAvailable[].key
      .details[].availableCount   seats left
  data.faresAvailable[].value.fares[].passengerFares[].serviceCharges[]
    type FarePrice -> base fare
    type Tax       -> GST
    TravelFee UDF/DUDF -> user development fee
    TravelFee ASF      -> aviation security fee
    TravelFee CUTE/RCS/WFE -> other statutory/airport fees
"""
from __future__ import annotations

from datetime import date, datetime, time

from ..core.http import payload_hash
from ..core.navitaire import split_charges
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "akasa"
SOURCE_TYPE = "airline"
CARRIER = "QP"


def _t(iso: str | None) -> time | None:
    try:
        return datetime.fromisoformat(iso).time()
    except (TypeError, ValueError):
        return None


def _fare_family(fare_value: dict) -> str | None:
    for f in fare_value.get("fares") or []:
        if f.get("productClass"):
            return f["productClass"]
        if f.get("classOfService"):
            return f["classOfService"]
    return None


def parse(resp: dict, origin: str, destination: str, travel_date: date,
          cabin: str = "economy") -> list[RawQuote]:
    utc, ist = capture_stamps()
    window = advance_window(travel_date, ist)
    digest = payload_hash(resp)
    data = resp.get("data") or {}
    fares_by_key = {f["key"]: f.get("value") or {} for f in (data.get("faresAvailable") or [])
                    if f.get("key")}

    quotes: list[RawQuote] = []
    for result in data.get("results") or []:
        for trip in result.get("trips") or []:
            for market in trip.get("journeysAvailableByMarket") or []:
                for j in market.get("value") or []:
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
                    for fare_ref in j.get("fares") or []:
                        fv = fares_by_key.get(fare_ref.get("fareAvailabilityKey"))
                        if not fv:
                            continue
                        p = split_charges(fv, fare_types={"FarePrice"}, tax_types={"Tax"})
                        total = round(sum(p.values()), 2)
                        if total <= 0:
                            continue
                        seats = next((d.get("availableCount") for d in (fare_ref.get("details") or [])
                                      if d.get("availableCount") is not None), None)
                        quotes.append(RawQuote(
                            **common,
                            fare_family=_fare_family(fv),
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
