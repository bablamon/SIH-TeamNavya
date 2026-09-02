# APIx — Real-time Airfare Price Index for India

Automated collection of Indian domestic airfares from airline and OTA portals, built to
augment the **Consumer Price Index** "Transport and Communication" sub-group.

**Smart India Hackathon 2026 · Problem Statement 26056 · MoSPI, Data Informatics &
Innovation Division**

CPI currently collects air fares by manual price collection from a limited set of ticketing
outlets. Over 90% of domestic tickets are now sold online, and fares on a single sector can
move 200–400% within a day. This project collects what an Indian traveller actually pays,
at fixed twice-daily snapshots, across a DGCA-weighted route basket and five
advance-purchase windows.

---

## Status

The **collection engine is built and tested**. Everything downstream of it is not yet written.

| Component | State |
|---|---|
| Multi-source scraping engine | **8 of 11 sources live**, tested |
| robots.txt gating + audit log | done |
| Automated test suite | 11 offline tests passing |
| Scheduled twice-daily collection | not yet |
| Cleaned / de-duplicated database | not yet |
| Index construction module | not yet |
| API (REST + SDMX) | not yet |
| Dashboard | design brief written, not built |
| DGCA back-test | not yet |

Being straight about this: the scrapers work well, but a scraper is a tool, not a running
system. Until the collection clock is scheduled, no history accumulates — and airfare
history cannot be back-filled.

---

## Sources

Eight live, covering **all five carriers** named in the problem statement.

| Source | Type | How | Per-flight | base/tax | UDF·ASF·GST |
|---|---|---|---|---|---|
| EaseMyTrip | OTA | raw HTTP | yes | yes | — |
| Cleartrip | OTA | raw HTTP | yes | yes | — |
| ixigo | OTA | raw HTTP (SSE) | yes | — | — |
| Yatra | OTA | raw HTTP | lowest fare/date | — | — |
| Air India | airline | raw HTTP | lowest fare/date | yes | — |
| Air India Express | airline | raw HTTP | lowest fare/date | yes | — |
| Akasa Air | airline | raw HTTP | yes | yes | **yes** |
| SpiceJet | airline | browser | yes | yes | **yes** |

**Blocked:** MakeMyTrip, Goibibo and IndiGo sit behind Akamai Bot Manager. Documented in
detail in [`scrapers/README.md`](scrapers/README.md), including proof that a
sensor-validated session cookie still does not get raw HTTP through. IndiGo fares are still
collected via the OTAs, so carrier coverage is unaffected.

---

## How it works

Most scraping projects drive a browser for every search. This one doesn't. Each portal's
own private JSON API was reverse-engineered, and we call those endpoints directly.

> A browser renders a page for a human. We skip the human — no page to render, no JavaScript
> to execute, no CSS selectors to break on redesign.

Requests climb an escalation ladder and stop at the cheapest rung that works:

```
1  plain HTTP, no cookies (curl_cffi, browser TLS fingerprint)   ← 6 sources
2  + a session warmed on the site's own page
3  + a token minted from the site's own auth endpoint            ← 2 sources
4  a real browser, intercepting the JSON the page fetches        ← 1 source
```

**Seven of eight sources never open a browser.** Measured, warm process, one search each:

| | median call | quotes |
|---|---|---|
| browserless sources | **1.6 s** | 31–463 |
| SpiceJet (browser) | **8.7 s** | 4 |

SpiceJet is on rung 4 only because raw HTTP was proven impossible — 8 TLS fingerprints
(Safari/Chrome/Firefox/Edge/iOS/Android), a warmed cookie session, and byte-identical
headers all returned `Forbidden`. Even then there is no UI driving: it loads the site's own
deep link and reads the JSON off the wire.

Three sources (Air India, Yatra, Air India Express) return **31–61 consecutive dates in one
request**, so all five advance-purchase windows cost a single call instead of five.

---

## Quickstart

```bash
pip install -r requirements.txt
python -m playwright install webkit     # SpiceJet only; the other 7 need no browser
```

Collect the day-one basket:

```bash
python -m scrapers.run --day-one --windows 1,7,15,30,45
```

Or a specific route and source:

```bash
python -m scrapers.run --routes DEL-BOM,BOM-DEL --sources cleartrip,easemytrip,akasa
```

Full seed basket, both directions, all sources:

```bash
python -m scrapers.run
```

Run the tests (offline — never touches a live site):

```bash
python tests/test_parsers.py
```

### Output

```
data/quotes/<run_id>.jsonl     one normalised quote per line
data/raw/<sha256>.json.gz      immutable copy of every upstream response
data/runs.jsonl                per-source success/failure counts per run
data/robots_audit.jsonl        every robots.txt allow/deny decision
```

`data/` is git-ignored. Once collection starts it becomes the single irreplaceable asset in
the project — back it up.

---

## Layout

```
scrapers/
  core/        quote.py    shared RawQuote schema
               http.py     throttled fetch, retry with jitter
               browser.py  WebKit response interception (SpiceJet only)
               navitaire.py  shared dotREZ service-charge splitter
               robots.py   robots.txt gate + audit log
  easemytrip/  client.py (endpoint) · parse.py (payload → RawQuote) · __init__.py
  cleartrip/   ·  ixigo/  ·  yatra/  ·  airindia/  ·  aiexpress/  ·  akasa/  ·  spicejet/
  routes.py    route basket + advance-purchase windows
  run.py       collection runner (CLI)
tests/         golden-file parser tests + fixture generator
```

Every adapter exposes the same three functions, so losing a source costs one folder:

```python
fetch(origin, destination, travel_date, cabin="economy") -> raw payload
parse(payload, origin, destination, travel_date)         -> list[RawQuote]   # pure, offline-testable
search(origin, destination, travel_date, cabin)          -> list[RawQuote]
```

`fetch` and `parse` stay separate so the test suite never needs the network.

---

## Compliance

Every request passes a robots.txt gate before it leaves, and every allow/deny decision is
appended to `data/robots_audit.jsonl` with timestamp, host, path, user agent and outcome.
That log is evidence, not a claim.

It is **log-only by default** — set `APIX_ROBOTS_ENFORCE=1` to obey robots.txt literally and
refuse denied URLs. The default is deliberate: whether to collect from a disallowed path is
a policy decision to be made and defended, not something a library should hide.

What the log currently shows: **ixigo's search path is disallowed**; EaseMyTrip's and
Cleartrip's are allowed. Surfaced rather than buried.

Also: one request per 1.5 s per host, an identifiable user agent with a contact address
(`APIX_USER_AGENT`), no personal data collected, no CAPTCHA solving, and no attempt to
evade a site that refuses us — three sources blocked us and collection from them stopped.

---

## Documentation

| Document | What it covers |
|---|---|
| [`scrapers/README.md`](scrapers/README.md) | Every endpoint, how each was reverse-engineered, why three are blocked, measured field coverage |
| [`DASHBOARD_BRIEF.md`](DASHBOARD_BRIEF.md) | Frontend spec — four screens, API contracts to mock, data constraints that change design decisions |
| [`SCRAPER_DECK_NOTES.md`](SCRAPER_DECK_NOTES.md) | Presentation notes with measured figures |
| [`ps26056-airfare-price-index.md`](ps26056-airfare-price-index.md) | Full build plan and index methodology |

Still to write: `METHODOLOGY.md`, `COMPLIANCE.md`, `API.md`, `VALIDATION.md`.

---

## Findings worth knowing

Three things that came out of building this and directly affect the index:

**Nearby-airport substitution is material.** 10–14% of quotes from the big OTAs come back
for a *different airport pair than requested* — typically Navi Mumbai (NMI) for a Mumbai
(BOM) search. Every quote records both the requested and returned pair plus an
`airport_substituted` flag. Stratum assignment must key off the requested pair or NMI fares
contaminate the BOM series.

**Only two carriers publish the statutory fee split.** Akasa and SpiceJet itemise UDF,
security fee and GST; everyone else lumps them. Observed GST was 5.1% of base fare, matching
the statutory 5% on domestic economy. For the other carriers these must be derived from
statutory rates and labelled as derived.

**Sold-out is not the same as missing.** Air India Express reports explicit `soldOut` and
`noFlights` flags — a fare absent because inventory sold out is information, not a
collection failure, and the index's missing-data handling depends on the distinction.

---

## Stack

Python 3.14 · [`curl_cffi`](https://github.com/lexiforest/curl_cffi) for TLS-fingerprinted
HTTP · Playwright (WebKit) for the single browser-based source.
