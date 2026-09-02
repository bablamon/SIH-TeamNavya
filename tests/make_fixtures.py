"""Refresh golden-file fixtures. Run by hand when a source changes its schema.

    python tests/make_fixtures.py

Hits each source once, trims the response to a few itineraries (keeping the
lookup tables the parsers dereference), and writes tests/fixtures/<source>.json.gz.
The test suite reads only these files, never the network.
"""
from __future__ import annotations

import gzip
import json
import pathlib
import sys
from datetime import date, timedelta

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from scrapers import aiexpress, airindia, akasa, cleartrip, easemytrip, ixigo, spicejet, yatra  # noqa: E402

OUT = pathlib.Path(__file__).parent / "fixtures"
TRAVEL = date.today() + timedelta(days=7)
KEEP = 3


def trim_emt(d):
    d = dict(d)
    d["j"] = [{**j, "s": (j.get("s") or [])[:KEEP]} for j in (d.get("j") or [])][:1]
    return d


def trim_cleartrip(d):
    d = dict(d)
    cards = {k: v[:KEEP] for k, v in (d.get("cards") or {}).items()}
    keep_toids = {c.get("travelOptionId") for cs in cards.values() for c in cs}
    stos = {k: v for k, v in (d.get("subTravelOptions") or {}).items() if k in keep_toids}
    keep_fids = {f for s in stos.values() for f in (s.get("fareIds") or [])}
    d["cards"] = cards
    d["subTravelOptions"] = stos
    d["fares"] = {k: v for k, v in (d.get("fares") or {}).items() if k in keep_fids}
    return d


def trim_ixigo(events):
    out = []
    for ev in events[:1]:
        data = dict(ev.get("data") or {})
        data["flightJourneys"] = [
            {**j, "flightFare": (j.get("flightFare") or [])[:KEEP]}
            for j in (data.get("flightJourneys") or [])
        ]
        out.append({**ev, "data": data})
    return out


def trim_navitaire(d, journeys_path):
    """Akasa/SpiceJet: keep a few journeys and only the fares they reference."""
    d = dict(d)
    data = dict(d.get("data") or {})
    keep_keys = set()
    results = []
    for res in (data.get("results") or [])[:1]:
        trips = []
        for trip in (res.get("trips") or [])[:1]:
            markets = []
            for m in (trip.get("journeysAvailableByMarket") or [])[:1]:
                js = (m.get("value") or [])[:KEEP]
                for j in js:
                    for f in j.get("fares") or []:
                        keep_keys.add(f.get("fareAvailabilityKey"))
                markets.append({**m, "value": js})
            trips.append({**trip, "journeysAvailableByMarket": markets})
        results.append({**res, "trips": trips})
    if results:
        data["results"] = results
        data["faresAvailable"] = [f for f in (data.get("faresAvailable") or [])
                                  if f.get("key") in keep_keys]
    trips = []
    for trip in (data.get("trips") or [])[:1]:
        js = (trip.get("journeysAvailable") or [])[:KEEP]
        for j in js:
            keep_keys.update((j.get("fares") or {}).keys())
        trips.append({**trip, "journeysAvailable": js})
    if trips:
        data["trips"] = trips
        data["faresAvailable"] = {k: v for k, v in (data.get("faresAvailable") or {}).items()
                                  if k in keep_keys}
    d["data"] = data
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("easemytrip", lambda: trim_emt(easemytrip.fetch("DEL", "BOM", TRAVEL))),
        ("cleartrip", lambda: trim_cleartrip(cleartrip.fetch("DEL", "BOM", TRAVEL))),
        ("ixigo", lambda: trim_ixigo(ixigo.fetch("DEL", "BOM", TRAVEL))),
        ("airindia", lambda: airindia.fetch("DEL", "BOM", TRAVEL, 7)),
        ("akasa", lambda: trim_navitaire(akasa.fetch("DEL", "BOM", TRAVEL), None)),
        ("spicejet", lambda: trim_navitaire(spicejet.fetch("DEL", "BOM", TRAVEL), None)),
        ("yatra", lambda: yatra.fetch("DEL", "BOM", TRAVEL, 7)),
        ("aiexpress", lambda: aiexpress.fetch("BLR", "BOM", TRAVEL, 7)),
    ]
    for name, fn in jobs:
        try:
            payload = fn()
        except Exception as e:  # noqa: BLE001
            print(f"  SKIP {name}: {type(e).__name__}: {e}")
            continue
        path = OUT / f"{name}.json.gz"
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            json.dump({"travel_date": TRAVEL.isoformat(), "payload": payload}, fh, default=str)
        print(f"  wrote {path.name}  ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    try:
        main()
    finally:
        from scrapers.core import browser
        browser.shutdown()
