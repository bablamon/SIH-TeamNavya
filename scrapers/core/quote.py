"""Shared normalised quote schema. Every adapter emits only this."""
from __future__ import annotations

from dataclasses import dataclass, asdict, field
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


@dataclass(slots=True)
class RawQuote:
    # provenance
    source_id: str                  # "easemytrip" | "indigo" | ...
    source_type: str                # "airline" | "ota"
    captured_at_utc: datetime
    captured_at_ist: datetime

    # market cell.
    # origin_iata/dest_iata are what the SOURCE returned; requested_* are what we
    # asked for. They differ when a source substitutes a nearby airport (EaseMyTrip
    # returns NMI for a BOM search). The stratum keys off requested_*; the gap is
    # what stops NMI fares silently contaminating the BOM series.
    origin_iata: str
    dest_iata: str
    requested_origin: str
    requested_dest: str
    travel_date: date
    advance_window_days: int        # travel_date - capture_date (IST)

    # product
    carrier_code: str
    flight_number: str             # "" when the source does not name the flight
    departure_time_local: time | None
    arrival_time_local: time | None
    stops: int | None          # None when a source publishes only a lowest-fare series
    cabin_class: str
    fare_family: str | None

    # money (INR)
    total_fare: float
    base_fare: float | None = None
    taxes_total: float | None = None
    udf: float | None = None
    security_fee: float | None = None
    gst: float | None = None
    convenience_fee: float | None = None
    currency: str = "INR"

    # supply
    seats_available: int | None = None
    is_sold_out: bool = False

    # audit. Full payload is stored once per fetch by the caller, not per quote.
    raw_payload_hash: str = ""

    @property
    def airport_substituted(self) -> bool:
        return (self.origin_iata, self.dest_iata) != (self.requested_origin, self.requested_dest)

    def as_dict(self) -> dict:
        d = asdict(self)
        d["travel_date"] = self.travel_date.isoformat()
        d["captured_at_utc"] = self.captured_at_utc.isoformat()
        d["captured_at_ist"] = self.captured_at_ist.isoformat()
        d["departure_time_local"] = self.departure_time_local.isoformat() if self.departure_time_local else None
        d["arrival_time_local"] = self.arrival_time_local.isoformat() if self.arrival_time_local else None
        return d


def capture_stamps() -> tuple[datetime, datetime]:
    """(utc, ist) for one collection moment."""
    utc = datetime.now(ZoneInfo("UTC"))
    return utc, utc.astimezone(IST)


def advance_window(travel_date: date, captured_at_ist: datetime) -> int:
    return (travel_date - captured_at_ist.date()).days
