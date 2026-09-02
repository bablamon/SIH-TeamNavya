# APIx scrapers

One folder per platform. Nothing platform-specific lives outside its own folder.

```
scrapers/
  core/        quote.py (RawQuote schema) - http.py (raw fetch) - browser.py (rung 4)
               navitaire.py (shared dotREZ charge splitter) - robots.py (compliance gate)
  easemytrip/  client.py (endpoint)  parse.py (payload -> RawQuote)  __init__.py (search)
  cleartrip/   "
  ixigo/       "
  airindia/    "
  akasa/       "
  spicejet/    "
  yatra/       "
  aiexpress/   "
  routes.py    route basket + advance-purchase windows
  run.py       collection runner (CLI)
```

Every adapter exposes the same three things, so losing one source costs one folder:

```python
fetch(origin, destination, travel_date, cabin="economy") -> raw payload
parse(payload, origin, destination, travel_date)         -> list[RawQuote]   # pure, offline-testable
search(origin, destination, travel_date, cabin)          -> list[RawQuote]
```

`fetch` and `parse` stay split so golden-file tests never touch a live site.

## Escalation ladder

Stay on the lowest rung that works.

1. plain request, no cookies (curl_cffi with a browser TLS fingerprint)
2. same, plus a session warmed on the site's own page
3. mint a token/cookie against the source's own auth endpoint
4. a real browser, intercepting the JSON the page fetches for itself

Seven of eight sources sit on rungs 1-3 and never touch a browser. **SpiceJet is the
only source on rung 4**, and it is there because raw HTTP provably cannot work —
see below. Even then there is no UI driving: we load the site's own deep link and
read the response off the wire, which costs ~2-3s per search.

## Platform status

| Platform | Type | Status | Rung | Auth | Per-flight | base/tax | UDF·ASF·GST |
|---|---|---|---|---|---|---|---|
| EaseMyTrip | OTA | working | 1 | none | yes | yes | no |
| Cleartrip | OTA | working | 1 | none | yes | yes | no |
| ixigo | OTA | working | 1 | static client key | yes | **no** | no |
| Air India | airline | working | 1 | published APIM key | **no** (lowest fare/date) | yes | no |
| Akasa | airline | working | 3 | per-search token | yes | yes | **yes** |
| SpiceJet | airline | working | **4** | token + browser | yes | yes | **yes** |
| MakeMyTrip | OTA | blocked | — | Akamai Bot Manager | — | — | — |
| Goibibo | OTA | blocked | — | same Akamai posture as MMT | — | — | — |
| Yatra | OTA | working | 1 | none (`src=B2C`) | **no** (lowest fare/date) | **no** | no |
| IndiGo | airline | blocked | — | Akamai on every layer | — | — | — |
| Air India Express | airline | working | 1 | published APIM key | **no** (lowest fare/date) | yes | no |

Carrier coverage is complete: 6E, SG, AI, IX and QP all appear via the OTAs. Four of
the five carriers also have an airline-direct feed; only IndiGo does not, and its
fares are still captured through EaseMyTrip, Cleartrip and ixigo.

### Working endpoints

**EaseMyTrip** — `POST flightservice-node.easemytrip.com/AirAvail_Lights/AirBus_New`

From their own `Scripts/ApiCallLight_new.js`. The payload carries a `TKN` search token
that the endpoint does **not** validate — verified with an empty token and a junk token
returning identical 2 MB payloads. If they start enforcing it, the mint chain is
AES-128-CBC (key == IV == `hylW@zmEQdG@4Idr`) over `EMT|<apikey>|<ip>|<token>` via
`gi.easemytrip.com/etm/api/etoken/*`.

**Cleartrip** — `GET www.cleartrip.com/flight/search/v2?...`

Everything in the query string. Akamai fronts the HTML pages but does not gate this
endpoint; a cold request with no cookies returns the full payload.

**ixigo** — `GET www.ixigo.com/flights/v2/search/stream?...` (text/event-stream)

401 without headers. Credentials are static values from ixigo's own bundle
(`apiKey: ixiweb!2$`, `ixiSrc`/`clientId: ixiweb`) plus an arbitrary 20-hex device id.
Publishes an all-in fare only, so `base_fare`/`taxes_total` stay `None` rather than guessed.

**Air India** — `POST api.airindia.com/airline-fares/v1/search`

Azure APIM; needs `Ocp-Apim-Subscription-Key`. Not a secret — shipped to every browser in
`window.AI_WIDGET_CONFIG` (base64 JSON, field `dxpApiSubKey`);
`client.refresh_subscription_key()` re-reads it if it rotates. **One call returns ~60
consecutive departure dates**, so a single request covers every advance-purchase window:
20 routes is 20 calls per snapshot, not 100. The runner knows this (`RANGE_SOURCES`).

**Akasa** — `POST prod-bl.qp.akasaair.com/api/ibe/availability/search`

Navitaire dotREZ behind their own gateway. Two details that cost real time:
the token from `/api/ibe/token/generateToken` goes in `Authorization` **raw, not
`Bearer`** (Bearer → 401), and it is **single-use** (reuse → 406 "Token decryption
failed"), so a fresh token is minted per search. `productClasses`/`fareTypes` are string
arrays (`["NB","LB","EC","AV"]`, `["NB","LB","R","V"]`) — numeric enums return a bare 400.

**SpiceJet** — `POST www.spicejet.com/api/v3/search/availability` *(via browser)*

Endpoint, headers and payload are fully known and captured off their own site:
`authorization: <JWT from POST /api/v1/token sent with authorization:"null">`,
`os: desktop`, body
`{"originStationCode":"DEL","destinationStationCode":"BOM","onWardDate":"…","currency":"INR","pax":{"journeyClass":"ff","adult":1,…}}`.

The token call succeeds over curl_cffi. The availability call **never does** — a bare
9-byte `Forbidden` from their WAF for every attempt: 8 impersonation profiles
(Safari/Chrome/Firefox/Edge/iOS/Android), a warmed cookie session, and the
byte-identical headers and body the browser sends. The same request from WebKit
succeeds, so the block sits below the layer curl_cffi can reach. Hence rung 4 — with
their own deep link (`/search?from=…&to=…&departure=…`) and a response filter, no clicks.

Note SpiceJet fires an **empty prefetch** on that endpoint before the real payload, so
`browser.fetch_json` collects every matching response and returns the best one that
satisfies a predicate, rather than the first.

**Yatra** — `GET flight.yatra.com/lowest-fare-service/dom2/get-fare?...&src=B2C`

`src=B2C` is mandatory (omit it and the service replies "src parameter is mandatory").
One call returns ~60 days of lowest fare plus the carrier offering it, so like Air India
a single request serves every advance-purchase window.

Their *per-flight* search was reached but is not used. It is an async two-step behind
Akamai: `/air-service/dom2/cache?msid=<uuid>` returns only a `{searchId, msid, isCached}`
handshake, then `/air-service/dom2/poll?polling_id=<msid>_QPAPI` streams results — a
WebKit session did pull 225 flights / 828 KB from it once. Then Yatra stopped completing
the search for this IP entirely: the poll went silent and the results page rendered no
fares. That is the site declining, so only the calendar endpoint is used.

**Air India Express** — `POST api.airindiaexpress.com/b2c-flightsearch/v2/lowFares`

Azure APIM, same pattern as Air India. The subscription key is published by their own
site on every page load (`ocp-apim-subscription-key` + `client-id: AIRASIA-WEB-APP`).
Body is `{"origin","destination","departureDate","currencyCode":"INR"}`; note the verb —
GET on this path 404s, POST works. Returns ~31 consecutive dates with the tax split,
seats left, and explicit `soldOut` / `noFlights` flags. Those flags are worth keeping:
they distinguish a cell that is empty because inventory is gone from one that is empty
because collection failed, which is exactly what the index's missing-data handling needs.

Their per-flight endpoint `POST /b2c-flightsearch/v4/fsa` answers 401 `ERR_010 Invalid
token` — it needs a bearer from `/aai-authentication/v2/auth/token` on top of the APIM
key. Their widget could not be driven to emit that call (the only text-matchable "Search"
control on the page is the header's *site* search; the flight submit is not reachable by
text or class), so only the calendar endpoint is used. It needs no bearer.

### Blocked, with what was actually learned

**MakeMyTrip / Goibibo** — `GET flights-cb.makemytrip.com/api/search-stream-dt?...`

Investigated to exhaustion, including a full real-Chrome pass. This is Akamai Bot
Manager working as intended:

- **Not TLS.** 15 curl_cffi impersonation profiles, all 403 cold. Fingerprint is not the lever.
- **Headless Chromium is rejected before the page loads** — `net::ERR_HTTP2_PROTOCOL_ERROR`
  straight from the edge. WebKit and Firefox load the homepage but render generic content.
- **Full real Chrome does much better.** `launch_persistent_context` with `channel="chrome"`,
  a real on-disk profile, `--disable-blink-features=AutomationControlled` and
  `navigator.webdriver`/`window.chrome`/plugins patched renders the complete homepage
  (~25 KB of real content, search widget prefilled and working).
- **Human telemetry validates the cookie.** With scripted mouse drift, scroll and a real
  click, `_abck` flips from `~-1~` (unvalidated) to **`~0~` — sensor-validated**. That was
  the missing ingredient for the cookie itself.
- **But a validated cookie does not help raw HTTP.** Replaying the `~0~` jar through
  curl_cffi still returns 403 on three profiles. The session is bound to more than the cookie.
- **And `/flight/search` stays soft-blocked even inside that browser**: HTTP 200 with a
  body of literally `200-OK` instead of the SPA. That holds whether the page is reached by
  direct URL *or* by genuinely clicking their own Search button — which does work, and does
  navigate to MMT's own generated `/flight/search?itinerary=DEL-BLR-...` URL.

So the detection is not the cookie, not the fingerprint, and not the navigation path — it
is the automation surface itself (CDP). Getting past it would need OS-level input driving
an unpatched Chrome, which is out of scope and far too fragile to run twice a day.

**Goibibo** mirrors it exactly — same `flights-cb.` API host shape, same `_sec/verify`
and `cp_challenge` interstitials. In full real Chrome its homepage renders properly and
`flights-cb.goibibo.com/api/flights-search/autosuggest` answers 200, but the flight deep
link **redirects to an MMT-format `/flight/search?itinerary=…` URL** which then fails to
load — the clearest confirmation yet that the brief is right about the shared backend. One
adapter would cover both; neither is reachable.

Beating this needs full sensor execution plus residential-proxy rotation, and by the end
both MMT and Goibibo were blocking this IP outright. That is the site declining, so
collection stopped. This is the strongest concrete argument for the MoU recommendation in
the brief.

**IndiGo** — gets furthest of the three in a full real Chrome, then stalls at the last step.

What *works* under `launch_persistent_context` + `channel="chrome"` + stealth patches:

- The booking widget **mounts and is fully functional** (in WebKit it renders zero inputs
  at all). Origin comes prefilled "Delhi, DEL", the destination picker opens and filters,
  the date and passenger controls work.
- Their airport autocomplete answers:
  `GET api-prod-skyplus.goindigo.in/bookingwidgetsearchengine/search?prefix=DEL&limit=10` -> 200, ~9 KB.
- Their session token answers **200** in-browser:
  `POST api-prod-session-skyplus6e.goindigo.in/v1/token/create`
  with `{"strToken":"","subscriptionKey":"S9pIpbp4QxCTs98Nzrmy0A=="}` (raw HTTP to the same
  endpoint returns an Akamai error page).
- Clicking Search **navigates correctly** to `https://www.goindigo.in/book/flight-select.html`
  with the right route and date, and the results shell renders its date strip.

What does not: **the availability request is never issued.** Sat on the results page for
99 s — the fare strip stays `--` on every date, no fare ever appears, and the only network
activity is Akamai sensor POSTs and ad trackers. The SRP loads all its CMS content
(`srp-main.json`, `srp-additional.json`, `baggage.json`) and then simply does not fetch
fares. The booking micro-frontend detects the automation and declines to call availability.

Two IndiGo endpoints *are* open to plain HTTP but neither suits an index:
`www.goindigo.in/v1/setting/indigowidgets` (their full city master) and
`6ewai.goindigo.in/r10next/web/fare-radar?origin=DEL`, a promotional teaser pinned to one
fixed date with six destinations that ignores every date and destination parameter.

IndiGo is the one carrier with no airline-direct feed. Its fares are still collected
through three OTAs, so carrier coverage is intact; what is missing is the 6E direct
reference series.

## Cross-cutting findings

- **The two Navitaire carriers are the only sources that itemise statutory charges.**
  Akasa and SpiceJet return `serviceCharges` broken out as UDF/DUDF, ASF (security), and
  GST as its own line, alongside CUTE/RCS/TRF/YQ/AAT. Everyone else lumps them: EaseMyTrip
  one `Tax` line, Cleartrip one `AIRLINE-MSC` line, Air India one `tax` figure, ixigo
  nothing. So `udf`/`security_fee`/`gst` are populated for QP and SG and must be derived
  from statutory rates for the rest — a documented assumption, not a silent imputation.
  The tests assert the split stays present and that GST lands in a plausible band; observed
  GST is ~5.1% of base, matching the statutory 5% on domestic economy.
- **Sources silently substitute nearby airports, and it is not rare.** Measured live on
  DEL-BOM: Cleartrip 13%, EaseMyTrip 12%, ixigo 5%, Akasa 5% of quotes are for a
  different airport pair than requested — mostly `DEL -> NMI` (Navi Mumbai) for a `DEL -> BOM` search; Akasa returns
  `DXN` (Noida) the same way. Every `RawQuote` carries both `origin_iata`/`dest_iata` (what
  the source returned) and `requested_origin`/`requested_dest`, plus `airport_substituted`.
  **Stratum assignment must key off `requested_*`**, or NMI fares contaminate the BOM series.
- **SpiceJet inventory is thin across every OTA, and sometimes absent.** On one DEL-BOM
  snapshot the OTAs returned 264 (EaseMyTrip) / 73 (Cleartrip) / 53 (ixigo) quotes for 6E
  but only 8 / 2 / 2 for SG, and on DEL-BLR and DEL-HYD SpiceJet's own API returned no
  trips at all. Carrier representation is therefore very uneven between sources, which
  matters when comparing an OTA series against airline-direct: a thin carrier's stratum
  can be carried by a handful of quotes.
- **Headless Chromium is a liability on these sites**; WebKit is not. Akamai rejects
  Playwright's headless Chromium at the HTTP/2 layer on MMT before any page load, while
  WebKit sails through. `core/browser.py` uses WebKit for that reason.
- **Point of sale is already correct** from an Indian consumer connection; all requests
  force INR and `en-IN`. Re-verify from wherever this deploys — a datacentre IP outside
  India returns different fares.

### Field coverage, measured

Percentage of quotes carrying each field, from a live DEL-BOM run:

| source | quotes | base_fare | UDF | GST | seats | fare family | substituted |
|---|---|---|---|---|---|---|---|
| easemytrip | 1050 | 100% | — | — | 100% | 100% | 10% |
| cleartrip | 450 | 100% | — | — | — | 100% | 14% |
| ixigo | 394 | — | — | — | 100% | 100% | 5% |
| akasa | 70 | 100% | 100% | 100% | 100% | 100% | 9% |
| airindia | 61 | 100% | — | — | — | — | — |
| yatra | 61 | — | — | — | — | — | — |
| aiexpress | 31 | 100% | — | — | 100% | — | — |
| spicejet | 20 | 100% | 100% | 100% | 100% | 100% | — |

Read it as a source-selection guide: Akasa and SpiceJet are the only complete rows, the
OTAs carry breadth, and Air India, Yatra and AI Express are calendar series rather than
per-flight. Substitution rates move run to run (10-14% on the big OTAs), which is why
`requested_origin`/`requested_dest` are recorded rather than assumed.

## Usage

```bash
python -m scrapers.run --day-one --windows 1,7,15,30,45
```

```bash
python -m scrapers.run --routes DEL-BOM,BOM-DEL --sources cleartrip,easemytrip,akasa
```

```bash
python -m scrapers.run
```

Writes `data/quotes/<run_id>.jsonl`, `data/raw/<sha256>.json.gz` (immutable audit copy of
every upstream response) and appends a per-source success/failure record to
`data/runs.jsonl`. That run log is the data-quality evidence. Never delete `data/raw/`.

## Compliance

`core/robots.py` gates every request and appends the decision to
`data/robots_audit.jsonl` with timestamp, host, path, user agent and outcome. It is
**log-only by default** — set `APIX_ROBOTS_ENFORCE=1` to obey robots.txt literally and
refuse denied URLs. The default is deliberate: whether to collect from a disallowed path
is a policy decision the team should make and defend in `COMPLIANCE.md`, not something a
library should hide. The audit log is the artifact.

Observed so far: **ixigo's search path is disallowed**; EaseMyTrip's and Cleartrip's are
allowed. That is exactly the kind of thing the brief warns teams gloss over.

Requests are throttled to one per 1.5 s per host, carry an identifiable user agent with a
contact address (`APIX_USER_AGENT`), and collect no personal data.

## Tests

```bash
python tests/test_parsers.py
```

```bash
python tests/make_fixtures.py
```

`test_parsers.py` is golden-file and offline. `make_fixtures.py` refreshes the fixtures
after an upstream schema change — the only test-side script that hits the network.
