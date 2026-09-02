"""Cleartrip response -> RawQuote. Pure function, no network.

Linkage:
  cards.J1[]                     itineraries (cardId, travelOptionId, summary)
  subTravelOptions{toid}.fareIds fare ids for that itinerary
  fares{fareId}.pricing          totalPrice / totalTax / totalBaseFare
  fares{fareId}.brand            fare family (SAVER, FLEXI, ...)
Cleartrip reports tax as a single AIRLINE-MSC component; there is no
UDF / security-fee / GST split to extract.
"""
from __future__ import annotations

from datetime import date, datetime, time

from ..core.http import payload_hash
from ..core.quote import RawQuote, advance_window, capture_stamps

SOURCE_ID = "cleartrip"
SOURCE_TYPE = "ota"


def _t(iso: str | None) -> time | None:
    try:
        return datetime.fromisoformat(iso).time()
    except (TypeError, ValueError):
        return None


def parse(resp: dict, origin: str, destination: str, travel_date: date) -> list[RawQuote]:
    utc, ist = capture_stamps()
    window = advance_window(travel_date, ist)
    digest = payload_hash(resp)
    fares = resp.get("fares") or {}
    stos = resp.get("subTravelOptions") or {}

    quotes: list[RawQuote] = []
    for journey_cards in (resp.get("cards") or {}).values():
        for card in journey_cards:
            s = card.get("summary") or {}
            legs = s.get("flights") or []
            dep, arr = s.get("firstDeparture") or {}, s.get("lastArrival") or {}
            if not legs:
                continue

            sto = stos.get(card.get("travelOptionId")) or {}
            fare_ids = sto.get("fareIds") or []
            if not fare_ids:
                continue

            common = dict(
                source_id=SOURCE_ID, source_type=SOURCE_TYPE,
                captured_at_utc=utc, captured_at_ist=ist,
                origin_iata=(dep.get("airport") or {}).get("code") or origin,
                dest_iata=(arr.get("airport") or {}).get("code") or destination,
                requested_origin=origin, requested_dest=destination,
                travel_date=travel_date, advance_window_days=window,
                carrier_code=legs[0].get("airlineCode") or "",
                flight_number="/".join(f"{l.get('airlineCode','')}-{l.get('flightNumber','')}" for l in legs),
                departure_time_local=_t((dep.get("airport") or {}).get("time")),
                arrival_time_local=_t((arr.get("airport") or {}).get("time")),
                stops=s.get("stops") if s.get("stops") is not None else len(legs) - 1,
                raw_payload_hash=digest,
            )

            for fid in fare_ids:
                fare = fares.get(fid)
                if not fare:
                    continue
                p = ((fare.get("pricing") or {}).get("totalPricing")) or {}
                if p.get("totalPrice") is None:
                    continue
                quotes.append(RawQuote(
                    **common,
                    cabin_class=(fare.get("cabinType") or "economy").lower(),
                    fare_family=fare.get("brand") or fare.get("fareFamilySubType"),
                    total_fare=float(p["totalPrice"]),
                    base_fare=p.get("totalBaseFare"),
                    taxes_total=p.get("totalTax"),
                ))
    return quotes
