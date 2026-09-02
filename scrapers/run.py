"""Collection runner: every source x route x advance window, twice a day.

    python -m scrapers.run --routes DEL-BOM,DEL-BLR --windows 1,7,15,30,45
    python -m scrapers.run --day-one            # 3 routes, start the clock today
    python -m scrapers.run --sources easemytrip,cleartrip

Writes three things under --out (default ./data):
  quotes/<run_id>.jsonl   one RawQuote per line
  raw/<sha256>.json.gz    the exact upstream response, once per fetch
  runs.jsonl              per-run, per-source success/failure counts

The raw payloads and the run log are the audit trail: any published number has
to be reproducible from them. Never delete raw/.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import gzip
import json
import pathlib
import traceback
import uuid
from datetime import date, timedelta

from . import aiexpress, airindia, akasa, cleartrip, easemytrip, ixigo, spicejet, yatra
from .core import robots
from .core.http import payload_hash
from .core.quote import capture_stamps
from .routes import DAY_ONE_ROUTES, SEED_ROUTES, WINDOWS, both_directions

SOURCES = {
    "easemytrip": easemytrip,   # OTA,     raw HTTP
    "cleartrip": cleartrip,     # OTA,     raw HTTP
    "ixigo": ixigo,             # OTA,     raw HTTP
    "airindia": airindia,       # airline, raw HTTP
    "akasa": akasa,             # airline, raw HTTP
    "spicejet": spicejet,       # airline, BROWSER -- see core/browser.py
    "yatra": yatra,             # OTA,     raw HTTP (daily lowest fare only)
    "aiexpress": aiexpress,     # airline, raw HTTP (daily lowest fare, 31d/call)
}

# Air India, Yatra and AI Express return a whole date range per call (~60/~60/~31
# days), so one request covers every window. Listed so the runner does not fan
# them out per window.
RANGE_SOURCES = {"airindia", "yatra", "aiexpress"}

# Sources whose parse() needs the cabin rather than the travel date.
CABIN_PARSE_SOURCES = {"akasa", "spicejet"}

# Sources that drive a real browser. They serialise on one browser thread, so
# fanning them out across many workers buys nothing.
BROWSER_SOURCES = {"spicejet"}


def _save_raw(raw_dir: pathlib.Path, payload) -> str:
    digest = payload_hash(payload)
    path = raw_dir / f"{digest}.json.gz"
    if not path.exists():
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            json.dump(payload, fh, default=str)
    return digest


def _collect_one(name, origin, dest, travel_date, raw_dir, cabin):
    """Returns (quotes, error). Never raises -- one dead source must not kill the run."""
    mod = SOURCES[name]
    try:
        if name in RANGE_SOURCES:
            payload = mod.fetch(origin, dest, travel_date)
            quotes = mod.parse(payload, origin, dest, cabin)
        elif name in CABIN_PARSE_SOURCES:
            payload = mod.fetch(origin, dest, travel_date, cabin)
            quotes = mod.parse(payload, origin, dest, travel_date, cabin)
        else:
            payload = mod.fetch(origin, dest, travel_date, cabin)
            quotes = mod.parse(payload, origin, dest, travel_date)
        _save_raw(raw_dir, payload)
        return quotes, None
    except Exception as e:  # noqa: BLE001 - degraded mode is the point
        return [], f"{type(e).__name__}: {e}"


def run(routes, windows, sources, out_dir: pathlib.Path, cabin="economy", workers=4):
    run_id = str(uuid.uuid4())
    utc, ist = capture_stamps()
    today = ist.date()

    robots.AUDIT_LOG = out_dir / "robots_audit.jsonl"
    quotes_dir = out_dir / "quotes"
    raw_dir = out_dir / "raw"
    for d in (quotes_dir, raw_dir):
        d.mkdir(parents=True, exist_ok=True)

    jobs = []
    for name in sources:
        # A range source needs one job per route; the rest need one per window.
        wins = [min(windows)] if name in RANGE_SOURCES else windows
        for origin, dest in routes:
            for w in wins:
                jobs.append((name, origin, dest, today + timedelta(days=w)))

    stats: dict[str, dict] = {s: {"ok": 0, "quotes": 0, "failed": 0, "errors": []} for s in sources}
    written = 0
    qpath = quotes_dir / f"{run_id}.jsonl"

    with open(qpath, "w", encoding="utf-8") as fh, cf.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(_collect_one, *j, raw_dir, cabin): j for j in jobs}
        for fut in cf.as_completed(futs):
            name, origin, dest, td = futs[fut]
            quotes, err = fut.result()
            s = stats[name]
            if err:
                s["failed"] += 1
                if len(s["errors"]) < 5:
                    s["errors"].append(f"{origin}-{dest} {td}: {err}")
                print(f"  FAIL {name:12} {origin}-{dest} {td}  {err[:90]}")
                continue
            s["ok"] += 1
            s["quotes"] += len(quotes)
            for q in quotes:
                fh.write(json.dumps(q.as_dict(), default=str) + "\n")
                written += 1
            print(f"  ok   {name:12} {origin}-{dest} {td}  {len(quotes)} quotes")

    record = {
        "run_id": run_id,
        "started_at_utc": utc.isoformat(), "started_at_ist": ist.isoformat(),
        "routes": [f"{o}-{d}" for o, d in routes], "windows": windows,
        "cabin": cabin, "quotes_written": written, "per_source": stats,
    }
    with open(out_dir / "runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return record, qpath


def main():
    p = argparse.ArgumentParser(description="APIx fare collection run")
    p.add_argument("--routes", help="comma list like DEL-BOM,BOM-DEL (default: seed basket, both directions)")
    p.add_argument("--day-one", action="store_true", help="3-route starter basket")
    p.add_argument("--windows", default=",".join(map(str, WINDOWS)))
    p.add_argument("--sources", default=",".join(SOURCES))
    p.add_argument("--cabin", default="economy")
    p.add_argument("--out", default="data")
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()

    if a.routes:
        routes = [tuple(r.strip().upper().split("-")) for r in a.routes.split(",") if r.strip()]
    elif a.day_one:
        routes = DAY_ONE_ROUTES
    else:
        routes = both_directions(SEED_ROUTES)

    sources = [s.strip() for s in a.sources.split(",") if s.strip()]
    unknown = set(sources) - set(SOURCES)
    if unknown:
        p.error(f"unknown sources: {sorted(unknown)}; known: {sorted(SOURCES)}")
    windows = [int(w) for w in a.windows.split(",")]

    rec, qpath = run(routes, windows, sources, pathlib.Path(a.out), a.cabin, a.workers)
    print(f"\nrun {rec['run_id']}  ->  {qpath}")
    for name, s in rec["per_source"].items():
        print(f"  {name:12} ok={s['ok']:<4} failed={s['failed']:<4} quotes={s['quotes']}")
    print(f"  total quotes: {rec['quotes_written']}")


if __name__ == "__main__":
    main()
