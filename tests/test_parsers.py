"""Golden-file parser tests. No network: CI reads tests/fixtures only.

Run:  python tests/test_parsers.py
Refresh fixtures after an upstream schema change:  python tests/make_fixtures.py
"""
from __future__ import annotations

import gzip
import json
import pathlib
import sys
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from scrapers import aiexpress, airindia, akasa, cleartrip, easemytrip, ixigo, spicejet, yatra  # noqa: E402
from scrapers.core.quote import RawQuote, advance_window  # noqa: E402

FIX = pathlib.Path(__file__).parent / "fixtures"


def load(name):
    with gzip.open(FIX / f"{name}.json.gz", "rt", encoding="utf-8") as fh:
        d = json.load(fh)
    return d["payload"], date.fromisoformat(d["travel_date"])


def check_common(quotes, source_id, travel_date, *, expect_flight_detail=True):
    assert quotes, f"{source_id}: parsed zero quotes from fixture"
    for q in quotes:
        assert isinstance(q, RawQuote)
        assert q.source_id == source_id
        assert q.currency == "INR", f"{source_id}: non-INR quote {q.currency}"
        assert q.total_fare > 0, f"{source_id}: non-positive fare {q.total_fare}"
        assert q.total_fare < 1_000_000, f"{source_id}: implausible fare {q.total_fare}"
        assert len(q.origin_iata) == 3 and len(q.dest_iata) == 3
        assert q.origin_iata != q.dest_iata
        # the requested pair must always be recorded, so a nearby-airport
        # substitution is visible instead of silently joining the wrong stratum
        assert q.requested_origin and q.requested_dest
        assert (q.requested_origin, q.requested_dest) == ("DEL", "BOM")
        assert q.raw_payload_hash, f"{source_id}: missing payload hash"
        # advance window must be derived, never assumed
        assert q.advance_window_days == advance_window(q.travel_date, q.captured_at_ist)
        if q.base_fare is not None and q.taxes_total is not None:
            gap = abs((q.base_fare + q.taxes_total) - q.total_fare)
            assert gap <= max(2.0, q.total_fare * 0.02), (
                f"{source_id}: base+tax != total ({q.base_fare}+{q.taxes_total} vs {q.total_fare})"
            )
        if expect_flight_detail:
            assert q.carrier_code, f"{source_id}: missing carrier"
            assert q.stops is not None and q.stops >= 0
    if expect_flight_detail:
        assert all(q.travel_date == travel_date for q in quotes)


def test_easemytrip():
    payload, td = load("easemytrip")
    q = easemytrip.parse(payload, "DEL", "BOM", td)
    check_common(q, "easemytrip", td)
    assert any(x.fare_family for x in q), "EMT should expose fare families"
    assert any(x.base_fare for x in q), "EMT should expose base fare"
    print(f"  easemytrip  {len(q)} quotes  cheapest={min(x.total_fare for x in q)}")


def test_cleartrip():
    payload, td = load("cleartrip")
    q = cleartrip.parse(payload, "DEL", "BOM", td)
    check_common(q, "cleartrip", td)
    assert any(x.base_fare for x in q), "Cleartrip should expose base fare"
    print(f"  cleartrip   {len(q)} quotes  cheapest={min(x.total_fare for x in q)}")


def test_ixigo():
    payload, td = load("ixigo")
    q = ixigo.parse(payload, "DEL", "BOM", td)
    check_common(q, "ixigo", td)
    # ixigo publishes an all-in fare only; base/tax must stay unset, not guessed
    assert all(x.base_fare is None and x.taxes_total is None for x in q)
    print(f"  ixigo       {len(q)} quotes  cheapest={min(x.total_fare for x in q)}")


def test_airindia():
    payload, td = load("airindia")
    q = airindia.parse(payload, "DEL", "BOM")
    # lowest-fare series: no flight number, no stops, one row per departure date
    check_common(q, "airindia", td, expect_flight_detail=False)
    assert all(x.source_type == "airline" for x in q)
    assert all(x.stops is None and x.flight_number == "" for x in q)
    assert len({x.travel_date for x in q}) == len(q), "one quote per departure date"
    print(f"  airindia    {len(q)} quotes  dates={min(x.travel_date for x in q)}..{max(x.travel_date for x in q)}")


def test_airport_substitution_is_visible():
    """Sources swap in nearby airports (EaseMyTrip returns NMI for a BOM search).
    The quote must expose that rather than pretending it was the requested sector."""
    payload, td = load("easemytrip")
    q = easemytrip.parse(payload, "DEL", "BOM", td)
    for x in q:
        expected = (x.origin_iata, x.dest_iata) != (x.requested_origin, x.requested_dest)
        assert x.airport_substituted == expected
    subs = [x for x in q if x.airport_substituted]
    print(f"  substitution check  {len(subs)}/{len(q)} quotes are nearby-airport swaps")


def test_akasa():
    payload, td = load("akasa")
    q = akasa.parse(payload, "DEL", "BOM", td)
    check_common(q, "akasa", td)
    assert all(x.source_type == "airline" for x in q)
    assert all(x.carrier_code == "QP" for x in q)
    _check_itemised(q, "akasa")
    print(f"  akasa       {len(q)} quotes  cheapest={min(x.total_fare for x in q)}")


def test_spicejet():
    payload, td = load("spicejet")
    q = spicejet.parse(payload, "DEL", "BOM", td)
    check_common(q, "spicejet", td)
    assert all(x.source_type == "airline" for x in q)
    assert all(x.carrier_code == "SG" for x in q)
    _check_itemised(q, "spicejet")
    print(f"  spicejet    {len(q)} quotes  cheapest={min(x.total_fare for x in q)}")


def _check_itemised(quotes, label):
    """The two Navitaire carriers are the only sources that itemise statutory
    charges. If that ever silently stops, the tax columns go quietly empty."""
    assert any(x.udf for x in quotes), f"{label}: expected a UDF line"
    assert any(x.security_fee for x in quotes), f"{label}: expected an ASF/security line"
    assert any(x.gst for x in quotes), f"{label}: expected a GST line"
    for x in quotes:
        parts = sum(v for v in (x.udf, x.security_fee, x.gst) if v)
        assert parts <= x.taxes_total + 1.0, (
            f"{label}: itemised charges {parts} exceed taxes_total {x.taxes_total}")
        # GST on domestic economy is 5% of base; allow drift for fees inside the base
        if x.gst and x.base_fare:
            rate = x.gst / x.base_fare
            assert 0.03 <= rate <= 0.14, f"{label}: implausible GST rate {rate:.3f}"


def test_yatra():
    payload, td = load("yatra")
    q = yatra.parse(payload, "DEL", "BOM")
    # calendar series: one row per departure date, carrier but no flight detail
    check_common(q, "yatra", td, expect_flight_detail=False)
    assert all(x.stops is None and x.flight_number == "" for x in q)
    assert len({x.travel_date for x in q}) == len(q), "one quote per departure date"
    assert any(x.carrier_code for x in q), "yatra tags the cheapest carrier per day"
    print(f"  yatra       {len(q)} quotes  dates={min(x.travel_date for x in q)}..{max(x.travel_date for x in q)}")


def test_aiexpress():
    payload, td = load("aiexpress")
    q = aiexpress.parse(payload, "BLR", "BOM")
    assert q, "aiexpress: parsed zero quotes"
    for x in q:
        assert x.source_id == "aiexpress" and x.source_type == "airline"
        assert x.carrier_code == "IX" and x.currency == "INR"
        assert x.total_fare > 0 and x.stops is None and x.flight_number == ""
        assert x.advance_window_days == advance_window(x.travel_date, x.captured_at_ist)
        if x.base_fare is not None and x.taxes_total is not None:
            assert abs((x.base_fare + x.taxes_total) - x.total_fare) < 1.0
    assert len({x.travel_date for x in q}) == len(q), "one quote per departure date"
    print(f"  aiexpress   {len(q)} quotes  dates={min(x.travel_date for x in q)}..{max(x.travel_date for x in q)}")


def test_parse_is_pure():
    """Parsing the same payload twice gives identical output -- no hidden state."""
    payload, td = load("cleartrip")
    a = cleartrip.parse(payload, "DEL", "BOM", td)
    b = cleartrip.parse(payload, "DEL", "BOM", td)
    assert [x.total_fare for x in a] == [x.total_fare for x in b]
    assert {x.raw_payload_hash for x in a} == {x.raw_payload_hash for x in b}


def test_empty_payload_is_survivable():
    """A blocked or empty upstream response must yield [], never an exception."""
    td = date(2026, 9, 3)
    assert easemytrip.parse({}, "DEL", "BOM", td) == []
    assert cleartrip.parse({}, "DEL", "BOM", td) == []
    assert ixigo.parse([], "DEL", "BOM", td) == []
    assert airindia.parse({}, "DEL", "BOM") == []
    assert akasa.parse({}, "DEL", "BOM", td) == []
    assert spicejet.parse({}, "DEL", "BOM", td) == []
    assert yatra.parse({}, "DEL", "BOM") == []
    assert aiexpress.parse({}, "BLR", "BOM") == []


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"\n{len(fns)} passed")
