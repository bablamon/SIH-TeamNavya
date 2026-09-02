# PS 26056: Real-time Airfare Price Index for India (APIx)

**Organization:** MoSPI, Data Informatics & Innovation Division (DIID)
**Category:** Software | **Theme:** Travel & Tourism
**Dataset reference:** https://esankhyiki.mospi.gov.in

---

## 1. What the problem actually is

CPI's "Transport and Communication" sub-group currently collects air fares by manual price collection from a limited set of ticketing outlets. Over 90% of domestic tickets are sold online, and fares on a single sector can move 200 to 400% within a day. So the manual series does not track what an Indian traveller actually pays.

The ask is an end-to-end platform that scrapes airline and OTA portals, normalises the quotes, and publishes a statistically defensible Airfare Price Index at daily, weekly and monthly frequency, with an API that NSO and RBI can consume.

### The judging reality

The scraper is the entry ticket, not the differentiator. Roughly a fifth of the value sits there. The rest sits in three places most teams skip:

| Area | Weight in practice | Why teams lose it |
| --- | --- | --- |
| Index methodology | High | They average raw prices and call it an index |
| Compliance defensibility | High | They claim "fully robots.txt compliant" while scraping disallowed paths |
| DGCA back-testing | High | They have no data history by finale day |
| Scraping engine | Moderate | Everyone builds one |
| Dashboard polish | Low | Pretty charts on a naive average get torn apart |

A statistics ministry judges whether the number could plausibly feed the CPI. Build for that reader.

---

## 2. Do this first: start the collection clock

The brief demands **at least 30 days of back-tested results**. That history cannot be manufactured at the finale.

Ship a crude collector this week. Two sources, three routes, ugly code, direct to Postgres. Then build the real system around a database that is already filling.

**Fixed snapshot times, IST.** Two per day (suggested 00:30 and 12:30). Inconsistent collection times inject noise you will not be able to explain when questioned.

Day-one minimum:
- 3 routes (DEL-BOM, DEL-BLR, BOM-BLR)
- 2 sources (one airline, one OTA)
- 5 advance-purchase windows (T+1, T+7, T+15, T+30, T+45)
- Append-only raw table, no cleaning yet

---

## 3. Scope definition

### Route basket
Selected on DGCA passenger-traffic data, not intuition. Target 15 to 20 sectors covering metro trunk routes, metro to tier-2, and at least two thin/regional sectors so the index is not purely a metro story.

Seed set: DEL-BOM, DEL-BLR, DEL-CCU, DEL-MAA, DEL-HYD, BOM-BLR, BOM-CCU, BOM-HYD, BLR-HYD, BLR-MAA, CCU-MAA, DEL-GAU, DEL-PNQ, BOM-GOI, DEL-SXR.

Directionality matters. DEL-BOM and BOM-DEL are separate strata; fares are not symmetric.

### Carriers
IndiGo, Air India, Air India Express, Akasa Air, SpiceJet.

### Sources
Five airline portals plus six OTAs (MakeMyTrip, Yatra, EaseMyTrip, Cleartrip, Ixigo, Goibibo). MakeMyTrip and Goibibo share a backend, so one adapter covers both.

### Advance-purchase windows
T+1, T+7, T+15, T+30, T+45. The window is the fixed dimension. This is what makes period-to-period comparison valid.

### Fare classes
Economy (saver/base), Economy flexible, Business where offered. Track separately; do not blend.

---

## 4. Critical detail: point-of-sale geography

**Fares are geo-priced.** Scraping from a European or US datacentre IP returns a different fare than an Indian consumer sees.

Requirements:
- Indian residential or ISP proxies
- Currency forced to INR
- Point-of-sale / country headers set to IN
- Locale and timezone consistent with an Indian session

If a judge asks whether the index reflects what an Indian traveller pays and the infrastructure sits in Frankfurt, the honest answer is no. Fix this before anything else in the scraping layer.

---

## 5. Scraping architecture

### Pattern
Reverse-engineered JSON endpoints as the primary fast path. Browser automation only as a token and cookie harvester feeding that path.

```
Playwright harvester ──> session/token pool (Redis, TTL)
                                  │
curl_cffi worker pool ────────────┘──> airline/OTA JSON endpoints
                                  │
                          raw_quotes (append-only, Postgres)
```

Reasoning: browser-per-request does not scale to 11 sources × 20 routes × 5 windows × 2 snapshots per day. The harvest-and-reuse split gives roughly two orders of magnitude more throughput on the same hardware.

### Known stack notes per source family
- IndiGo and SpiceJet sit on Navitaire-family booking engines
- Air India moved to an Amadeus stack post-Tata acquisition
- Akamai Bot Manager fronts several of these, so TLS fingerprinting via `curl_cffi` and session reuse matter more than raw request volume
- OTA endpoints are often GraphQL or internal REST with signed request payloads

Verify each of these yourself. Treat the list as a starting hypothesis, not fact.

### Pluggable adapter interface

Every source implements the same contract, so losing one source mid-competition costs one adapter and not the demo.

```python
class FareSource(Protocol):
    source_id: str          # "indigo" | "mmt" | ...
    source_type: str        # "airline" | "ota"

    async def health_check(self) -> HealthStatus: ...

    async def search(
        self,
        origin: str,
        destination: str,
        travel_date: date,
        cabin: CabinClass,
    ) -> list[RawQuote]: ...
```

`RawQuote` is the shared normalised schema. Adapters own all source-specific ugliness and emit nothing else.

### Anti-bot and resilience
- Per-domain token-bucket rate limiter, conservative defaults
- Exponential backoff with jitter, circuit breaker per source
- Session rotation with TTL and health scoring
- Store the raw response hash on every quote for audit and replay
- On sustained block, mark source degraded and continue; never let one source fail the run

### Orchestration
Prefect or Celery Beat for the two daily runs. Each run writes a `collection_run` row with start/end time, per-source success counts, and failure reasons. That table is your data quality evidence.

---

## 6. Compliance: turn the weak point into a recommendation

Several of these sites disallow search paths in robots.txt. You cannot honestly claim full compliance while scraping them. Do not pretend to. Judges from a government department will notice.

### What to build
1. **Gating robots parser.** Every request passes through it, every allow/deny decision is logged with timestamp and matched rule. Produce this log as an artifact.
2. **Per-source ToS review table.** Source, relevant clause, our assessment, mitigation.
3. **Rate limiting well below any plausible harm threshold**, documented in requests per minute per domain.
4. **No personal data collected.** State this explicitly; DPDP Act obligations do not attach to public fare quotes with no data principal involved.
5. **Identifiable user agent** with contact address, and a public statement of purpose.

### The policy argument to make
Frame the prototype as the technical specification for a sanctioned data feed, not as a permanent scraping operation.

> The adapter interface is source-agnostic. Any scraper adapter can be replaced by an official carrier or OTA data feed without changing the index computation layer. We recommend MoSPI pursue data-sharing MoUs with scheduled carriers and major OTAs; this prototype defines the minimum field set such a feed must carry.

That reframing is what a statistical agency wants to hear. It converts a legal liability into a roadmap.

---

## 7. Data model

Three layers, strictly separated. Raw is immutable; everything downstream is reproducible from it.

### `raw_quotes` (append-only, TimescaleDB hypertable)
```
quote_id            uuid pk
collection_run_id   uuid fk
captured_at_utc     timestamptz     -- hypertable partition key
captured_at_ist     timestamptz
source_id           text
source_type         text
origin_iata         char(3)
dest_iata           char(3)
travel_date         date
advance_window_days int             -- travel_date - capture_date
carrier_code        text
flight_number       text
departure_time_local time
arrival_time_local   time
stops               int
cabin_class         text
fare_family         text
base_fare           numeric(10,2)
taxes_total         numeric(10,2)
udf                 numeric(10,2)
security_fee        numeric(10,2)
gst                 numeric(10,2)
convenience_fee     numeric(10,2)
total_fare          numeric(10,2)
currency            char(3)
seats_available     int null
is_sold_out         boolean
raw_payload_hash    text
raw_payload         jsonb
```

### `clean_quotes`
Same grain, plus `outlier_flag`, `outlier_reason`, `imputed`, `imputation_method`, `stratum_id`.

### `strata`
```
stratum_id, origin, dest, carrier, advance_window, cabin_class, fare_family, weight, weight_source, weight_vintage
```

### `index_values`
```
index_id, frequency, ref_period, stratum_id null, index_value,
base_period, config_hash, computed_at, revision_no
```

`config_hash` is non-negotiable. Any published index value must be reproducible from raw data plus the config at that hash. Statistical agencies care about reproducibility above nearly everything else.

---

## 8. Cleaning pipeline

Order matters.

1. **Deduplication.** Same flight, same source, same snapshot. Keep lowest total fare.
2. **Currency and unit normalisation.** Reject anything not INR.
3. **Structural validation.** `base_fare + taxes + fees ≈ total_fare` within tolerance. Flag mismatches rather than silently correcting.
4. **Cross-source reconciliation.** The same flight appears on the airline site and several OTAs. Decide and document: airline-direct fare is the reference; OTA quotes form a separate parallel series so the convenience-fee spread can be measured. Do not average across sources into one number.
5. **Outlier detection.** Within-stratum, using median absolute deviation rather than standard deviation. Airfare distributions are right-skewed and heavy-tailed; a 3-sigma rule will discard real fares. Flag, never hard-delete.
6. **Missing data handling.** See below. This is a scoring opportunity.

### Missing data is not missing at random

This is the insight that separates a real submission from a student project.

When a flight sells out, the **cheapest fare buckets disappear first**. So:

- Naive deletion biases the index **downward** precisely during demand surges, which is when the index matters most.
- Carry-forward imputation biases period-to-period change **toward zero**, flattening exactly the volatility the brief asks you to capture.

Approach: stratum-level imputation using the observed movement of comparable strata (same route, adjacent advance window; or same route, other carriers) applied to the last observed price for the missing cell. Record `imputed = true` and the method. Publish the imputation share alongside every index value, and publish an unimputed variant for comparison.

Being able to explain this on stage is worth more than any dashboard feature.

---

## 9. Index methodology

Airfares are among the hardest items in any CPI. There is genuine international literature on it (ILO CPI Manual chapter on hard-to-measure items, Eurostat HICP guidance on travel services, and BLS documentation of its airline fare index). Signal that you know this exists.

### The comparability problem
A seat on 6E-2134 for 15 September is not the same product at T+30 as at T+1. They cannot be compared. **So you fix the lead time, not the flight.** The stratum, not the flight, is the thing tracked over time.

### Elementary aggregate
```
stratum = route(directional) × carrier × advance_window × cabin_class × fare_family
```

### Elementary index: Jevons
Geometric mean of price relatives.

```
I_elem = ∏ (p_t,i / p_0,i)^(1/n)
```

Use Jevons, not Dutot or Carli. Standard practice for high-variance items with consumer substitution, and it is not distorted by right-skew the way an arithmetic mean is. Be ready to say why in one sentence.

### Upper-level aggregation
Weighted arithmetic aggregation of elementary indices, Laspeyres form, chained annually so weights can be refreshed without breaking the series.

```
APIx_t = Σ_s ( w_s · I_s,t )   /   Σ_s w_s
```

**Weights** derived from DGCA passenger-traffic data: sector-level passengers carried for route weights, carrier market share for carrier weights within a route. Document the vintage.

The brief says "PSD given routes and weights." That is ambiguous, most likely passenger segment data. **State your interpretation explicitly in the presentation** and note the alternative. Judges respond far better to a documented assumption than to a silent guess.

### Advance-window aggregation
Do not weight the five windows equally. Booking-curve distribution is heavily skewed toward short lead times in the Indian market. Use a stated booking-lead-time distribution as weights, cite the source, and expose it as a config parameter so it can be updated when better data arrives.

### Tax and fee treatment
CPI follows the acquisition approach, so the headline index is built on **total fare paid**.

Publish three variants:
- **Headline APIx**: total fare including taxes, UDF, security fee, GST
- **Base-fare APIx**: airline base fare only, useful for isolating carrier pricing behaviour from policy-driven charges
- **OTA-inclusive APIx**: adds convenience fee

Flag the convenience fee as an open methodological question. It is arguably payment for a distinct intermediation service rather than part of the transport price. Raising the question scores better than quietly picking a side.

GST on domestic air travel: 5% on economy, 12% on premium/business. Keep the rate in config, not code, since it can change.

### Seasonal adjustment
Run X-13ARIMA-SEATS (`statsmodels.tsa.x13` or the `pmdarima` route) with a **moving-holiday regressor for Diwali**. Indian festival timing shifts across the Gregorian calendar. An airfare index without moving-holiday adjustment is measuring the calendar, not inflation.

Almost no competing team will do this. It is a strong differentiator and it is genuinely correct.

### Versioned methodology config

```yaml
apix:
  version: "1.2.0"
  base_period: "2026-09"
  elementary_formula: jevons
  upper_formula: laspeyres_chained
  weights:
    route: dgca_sector_passengers_2025_26
    carrier: dgca_carrier_share_2025_26
    advance_window:
      T+1:  0.28
      T+7:  0.24
      T+15: 0.20
      T+30: 0.16
      T+45: 0.12
  outlier:
    method: mad
    threshold: 3.5
  imputation:
    method: stratum_movement
    max_consecutive_periods: 5
  tax_treatment: acquisition_total
```

Hash this file. Store the hash on every index row.

---

## 10. Back-testing against DGCA

### Sources
- DGCA monthly airfare monitoring (selected sectors, published in fare buckets)
- DGCA monthly traffic statistics (passengers carried by sector and carrier)
- eSankhyiki CPI Transport and Communication sub-group series

### Metrics to report
- Pearson and Spearman correlation, APIx month-on-month against DGCA sector average month-on-month
- MAPE at sector level
- Directional agreement rate (share of months where both move the same way)
- Comparison of APIx against the existing CPI Transport sub-group, with commentary on divergence

### The lag problem, handled honestly
DGCA publishes roughly a month behind. Your live 30 days may have no published counterpart by finale day. Bridge it:

1. Scrape and structure the DGCA archive for the last 18 to 24 months.
2. Validate the **methodology** on historical windows where both series exist.
3. Present the live 30 days as the operational proof, and the historical validation as the statistical proof.

Say this out loud in the presentation. Pre-empting the obvious objection is stronger than being caught by it.

---

## 11. API and dashboard

### API (FastAPI)
```
GET /v1/index?frequency=daily&from=&to=&variant=headline
GET /v1/index/strata?route=DEL-BOM&window=7
GET /v1/routes
GET /v1/methodology                 # returns active config + hash
GET /v1/quality?date=               # coverage, imputation share, source health
GET /v1/sdmx/data/APIX/...          # SDMX-JSON
```

**Ship the SDMX-JSON endpoint.** SDMX is the actual standard national statistical offices and central banks use to exchange statistics. Offering it, alongside plain REST, signals you understand who the consumer is. Very few teams will know this exists.

Add API keys, per-key rate limits, and an OpenAPI spec.

### Dashboard (React)
Exactly the four things the brief names, done well, plus quality transparency:

1. **Index trend** with variant toggle (headline / base fare / OTA-inclusive), seasonally adjusted overlay, and revision markers
2. **Sector-wise heatmap**, route × month, index change
3. **Lead-time elasticity curve**, price against advance-purchase window, per route, showing the booking curve shape
4. **Coverage and quality panel**, per source per day: quotes collected, success rate, imputation share, outliers flagged

Number four is not decoration. It is what convinces a statistician the pipeline is honest.

---

## 12. Testing and documentation

The brief explicitly requires automated testing and documentation. Cheap marks, commonly dropped.

### Tests
- **Golden-file parser tests.** Saved raw responses per source, asserted against expected `RawQuote` output. CI never touches a live site.
- **Synthetic index test.** Hand-computed inputs, known expected index value. This is the test that proves the maths.
- **Property tests** (Hypothesis): index is invariant to quote ordering; identical prices in both periods give exactly 100; scaling all prices by k scales the index by k.
- **Pipeline integration test** on a seeded fixture database.
- **Data quality monitors** running in production: row counts, null rates, outlier share, imputation share, per source per day, with alerting.

### Documentation
- `README.md`: architecture, quickstart, deployment
- `METHODOLOGY.md`: the full index specification. This is the document that wins the round. Write it as if for an NSO methodological review, with formulas, choices, and rejected alternatives.
- `COMPLIANCE.md`: robots.txt policy, ToS review table, rate limits, DPDP position, MoU recommendation
- `API.md` plus live OpenAPI
- `VALIDATION.md`: DGCA back-test results
- ADRs for the non-obvious calls (Jevons over Dutot, imputation method, cross-source policy)

---

## 13. Deployment

Docker Compose on a single dedicated server, orchestrated through Coolify. Postgres with TimescaleDB, Redis for the session pool and task queue, FastAPI, React static build, Traefik for TLS.

Nightly `pg_dump` to object storage. The collected history is the single irreplaceable asset in this project; treat backups accordingly.

---

## 14. Deliverables checklist

Mapped directly to the brief's "Expected Solution":

- [ ] (a) Multi-source scraping engine, 11 adapters, scheduled daily extraction, Indian point-of-sale
- [ ] (a) Compliance layer with auditable robots.txt gating log
- [ ] (b) Cleaned, de-duplicated airfare database with full metadata (origin, destination, carrier, advance window, fare class, base fare, taxes, total)
- [ ] (c) Index construction module, DGCA route and carrier weights, versioned config
- [ ] (c) Seasonal adjustment with Diwali moving-holiday regressor
- [ ] (d) Interactive dashboard: trend, heatmap, lead-time elasticity, quality panel
- [ ] API including SDMX-JSON
- [ ] 30+ days of live collected data
- [ ] Back-test against DGCA published average fares, with metrics
- [ ] Automated test suite in CI
- [ ] METHODOLOGY.md and COMPLIANCE.md
- [ ] Demo script and fallback plan

---

## 15. Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Source blocks scraper mid-competition | High | 11 sources, adapter isolation, degraded-mode operation, demo from database |
| Insufficient data history at finale | Fatal | Start collecting week one, non-negotiable |
| Geo-pricing invalidates the index | High | Indian residential/ISP proxies, INR, IN point of sale, verified early |
| Compliance challenge from judges | High | Honest COMPLIANCE.md, MoU recommendation, adapter swap path |
| DGCA data unavailable for live window | Medium | Historical methodology validation plus live operational proof |
| Live demo failure on stage | High | Pre-populated DB, one live scrape against the most reliable source only |

---

## 16. Points to state explicitly in the presentation

Ambiguity handled openly reads as rigour. Ambiguity handled silently reads as a guess.

1. Interpretation of "PSD given routes and weights", with the alternative noted
2. Cross-source policy: airline-direct as reference, OTA as parallel series, not averaged
3. Convenience fee treatment, raised as an open methodological question
4. Advance-window weighting source and its uncertainty
5. Robots.txt position, stated plainly rather than glossed
6. Imputation approach and the direction of bias it corrects

---

## 17. Suggested build order

**Week 1.** Crude collector live, two sources, three routes, twice daily. Postgres up. History starts accumulating.

**Week 2.** Adapter interface finalised. Airline adapters (5). Indian proxy layer verified against a known consumer-facing fare. Robots gating layer.

**Week 3.** OTA adapters (6). Cleaning pipeline. Outlier and imputation logic. Golden-file tests.

**Week 4.** Index module. Weights from DGCA. Config versioning. Synthetic index test. Seasonal adjustment.

**Week 5.** API including SDMX. Dashboard. Quality panel.

**Week 6.** DGCA archive scrape and back-test. METHODOLOGY.md and COMPLIANCE.md. Demo rehearsal with the fallback path.

Collection runs continuously from week 1 throughout. That clock never stops.
