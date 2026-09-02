# APIx Dashboard — Frontend Brief

**Project:** Real-time Airfare Price Index for India (SIH PS 26056, MoSPI)
**For:** Frontend designer / React developer
**Status of the backend:** scrapers are built and collecting (8 live sources). The index
engine and the API described below are **not built yet** — design against the contracts in
§4 and mock the data. The shapes here are final enough to build against.

---

## 1. Who is actually looking at this

Not consumers. Not travel shoppers. The audience is **statisticians at a government
statistics ministry** deciding whether this number could plausibly feed the Consumer Price
Index, plus judges at a hackathon finale who will have seen a dozen pretty charts already.

Three consequences for the design:

1. **Credibility beats polish.** A chart that shows its own error bars, imputation share
   and revision history is worth more than a beautiful chart that hides them.
2. **Every number must be traceable.** A user should always be able to get from a plotted
   point to "which config produced this, on what data, with how much of it imputed".
3. **Do not decorate.** No gradients-for-the-sake-of-it, no animated counters, no
   dark-glassmorphism dashboard aesthetic. Think Eurostat / RBI / ONS, not a crypto app.

The single most valuable screen is **#4, the quality panel** — the one most teams treat as
an afterthought. Give it equal weight to the headline chart.

---

## 2. The four screens

The problem statement names four deliverables. Build exactly these, well, plus a thin
shell around them. Resist adding a fifth.

### Screen 1 — Index trend (the landing view)

A time series of the APIx index value. This is the headline number.

- **Main series:** index value over time. Base period = 100 (annotated on the axis).
- **Frequency toggle:** daily / weekly / monthly. Daily will be noisy — that is expected
  and correct, do not smooth it silently.
- **Variant toggle — this is not cosmetic, it is three different indices:**
  - `headline` — total fare paid including taxes, UDF, security fee, GST
  - `base_fare` — airline base fare only, isolates carrier pricing from policy charges
  - `ota_inclusive` — adds OTA convenience fee
  Show one at a time, but make switching instant and make the current variant unmissable.
- **Seasonally adjusted overlay:** a second, dashed line. Toggleable. Needs a legend that
  makes clear which is raw and which is adjusted.
- **Revision markers:** small ticks on the x-axis where a published value was later
  revised. Hovering shows old value → new value → reason. Statistical agencies revise;
  showing it is a credibility signal, not an admission of failure.
- **Imputation share:** a small bar or area strip **directly beneath the main chart, on
  the same x-axis**. Not in a separate tab, not behind a tooltip. When the index moves and
  imputation was high that day, the reader must see both facts at once.

### Screen 2 — Sector heatmap

Route × time-period grid, cell colour = index change.

- Rows are **directional routes**: `DEL→BOM` and `BOM→DEL` are two separate rows, never
  merged. Fares are not symmetric. Expect 30–40 rows (15–20 sectors × 2 directions).
- Columns are months (or weeks, if a frequency toggle is included).
- **Diverging colour scale centred on zero** — increases one hue, decreases the other.
  Never a single-hue sequential ramp; the sign of the change is the whole point.
- **Missing cells must look different from zero-change cells.** Hatching or a neutral grey,
  never the mid-point colour of the diverging scale. This will happen often on thin routes.
- Click a cell → drills into Screen 3 filtered to that route.

### Screen 3 — Lead-time elasticity curve

Price against advance-purchase window, per route. This is the booking-curve shape.

- **Only five x-positions exist: T+1, T+7, T+15, T+30, T+45.** It is a five-point line
  with visible markers, not a smooth dense curve. Do not spline it into looking like
  continuous data — that would misrepresent the sampling.
- Route selector. Optionally overlay 2–3 routes for comparison, but default to one.
- Y-axis is fare in INR (not index) — this screen answers "what does booking earlier
  save you", which is a level question, not an index question.
- Realistic shape: fares fall as the window widens, steeply between T+1 and T+7, then
  flattening. Expect ₹6,000–₹14,000 on DEL–BOM.

### Screen 4 — Coverage & quality panel

Per source, per day. This is the screen that convinces a statistician the pipeline is honest.

- **Source health grid** — one row per source (8 live, see §3), showing:
  quotes collected, success rate, last successful run, and a status of
  `ok` / `degraded` / `blocked`.
- **Degraded is a first-class state, not an error.** A source can fail for a day and the
  index still publishes. The UI must communicate "this ran without source X" calmly, not
  with a red alarm.
- Imputation share per day, outlier share per day.
- **Nearby-airport substitution rate** — see §5, this is real and needs a row.
- A visible **methodology version + config hash**, with a link to `/v1/methodology`.
  Every published index value is reproducible from raw data plus that hash; surfacing it
  is the reproducibility claim made concrete.

---

## 3. What data actually exists (read this before designing)

I built the scrapers, so these are measured facts, not assumptions. Several of them
constrain the design.

**Eight live sources**, of two kinds:

| Source | Type | Granularity |
|---|---|---|
| EaseMyTrip | OTA | per-flight |
| Cleartrip | OTA | per-flight |
| ixigo | OTA | per-flight |
| Akasa | airline | per-flight |
| SpiceJet | airline | per-flight |
| Air India | airline | **lowest fare per date only** |
| Air India Express | airline | **lowest fare per date only** |
| Yatra | OTA | **lowest fare per date only** |

Three sources (MakeMyTrip, Goibibo, IndiGo) are blocked by bot protection. IndiGo fares
are still captured via the OTAs, so carrier coverage is complete.

**Design consequences:**

1. **Three sources have no flight number, departure time or stop count.** Any UI element
   promising a flight-level drilldown must degrade gracefully — or be scoped to the five
   per-flight sources and say so.
2. **Only Akasa and SpiceJet report the UDF / security-fee / GST split.** Everyone else
   gives one lumped tax figure. A "fare composition" breakdown widget can only be honest
   for those two carriers; for the rest the components are derived from statutory rates
   and must be **labelled as derived**.
3. **Airline-direct and OTA are separate parallel series and must never be averaged into
   one number.** This is a stated methodological position, not an implementation detail.
   If the UI offers a source filter, `airline-direct` and `OTA` are two views, not two
   checkboxes that sum.
4. **Volume is lopsided.** A single route/window snapshot yields ~1,000 quotes from
   EaseMyTrip but ~20 from SpiceJet. Any per-source visual weighted by raw count will be
   dominated by one OTA — weight by stratum, or show counts on a log scale.

---

## 4. API contracts to build against

FastAPI, JSON, all read-only. **None of this is implemented yet** — mock it. Shapes are
derived from the agreed data model and are stable enough to design to.

### `GET /v1/index`
Query: `frequency=daily|weekly|monthly`, `from`, `to`, `variant=headline|base_fare|ota_inclusive`, `seasonally_adjusted=true|false`

```json
{
  "frequency": "daily",
  "variant": "headline",
  "base_period": "2026-09",
  "config_hash": "a3f9c1e8",
  "methodology_version": "1.2.0",
  "series": [
    { "ref_period": "2026-09-14", "index_value": 103.42,
      "index_value_sa": 102.87,
      "imputation_share": 0.06, "coverage": 0.94,
      "revision_no": 0, "revised_from": null }
  ]
}
```

### `GET /v1/index/strata`
Query: `route=DEL-BOM`, `window=7`, `carrier=`, `cabin=`

Returns the elementary indices beneath the headline — the drilldown behind Screens 2 and 3.

```json
{
  "stratum_id": "DEL-BOM|6E|T+7|economy|saver",
  "route": "DEL-BOM", "carrier": "6E", "advance_window": 7,
  "cabin_class": "economy", "fare_family": "saver",
  "weight": 0.031, "weight_source": "dgca_sector_passengers_2025_26",
  "series": [ { "ref_period": "2026-09-14", "index_value": 101.9, "n_quotes": 212, "imputed": false } ]
}
```

### `GET /v1/routes`
Powers every route selector. Directional.

```json
{ "routes": [
  { "code": "DEL-BOM", "origin": "DEL", "destination": "BOM",
    "origin_city": "New Delhi", "destination_city": "Mumbai",
    "weight": 0.084, "active": true, "tier": "metro_trunk" }
]}
```

### `GET /v1/quality`
Query: `date=` or `from`/`to`. Powers Screen 4.

```json
{
  "date": "2026-09-14",
  "runs": [ { "run_id": "…", "snapshot_ist": "00:30", "status": "complete" } ],
  "sources": [
    { "source_id": "easemytrip", "source_type": "ota", "status": "ok",
      "quotes": 10480, "success_rate": 1.0, "last_success_utc": "2026-09-14T19:02:11Z" },
    { "source_id": "spicejet", "source_type": "airline", "status": "degraded",
      "quotes": 0, "success_rate": 0.0, "last_success_utc": "2026-09-13T19:04:52Z",
      "note": "WAF block, retrying next snapshot" }
  ],
  "totals": { "quotes": 24193, "imputation_share": 0.06,
              "outlier_share": 0.014, "substitution_share": 0.11 }
}
```

### `GET /v1/methodology`
Returns the active config plus its hash. Render as a readable panel, not a raw JSON dump —
formula choices, weights, outlier thresholds. Linked from every screen's footer.

### `GET /v1/sdmx/data/APIX/...`
SDMX-JSON, the format national statistical offices and central banks actually exchange
data in. **No UI needed** — just surface that it exists, on the methodology or API page.
It is a credibility signal for the judging audience, not a user feature.

---

## 5. States you must design for

These are not edge cases. They will all occur on demo day.

| State | When | What it must communicate |
|---|---|---|
| **Loading** | index recompute | Skeletons, not spinners. Charts keep their axes. |
| **Partial data** | one source down | Chart renders; a badge says which source is missing. Never blank the screen. |
| **Imputed point** | fare cell missing | Visually distinct marker (hollow / dashed segment). Tooltip names the imputation method. |
| **Revised value** | index restated | Marker + old→new in tooltip. |
| **No data** | thin route, early date | Explicit "not collected" — never render as zero or as a gap that reads like zero. |
| **Sold out** | inventory gone | Distinct from "not collected". Two sources report this explicitly and it is meaningful signal, not absence. |
| **Substituted airport** | ~10–14% of OTA quotes | See below. |

**On substitution:** 10–14% of quotes from the big OTAs come back for a *different airport
pair than requested* — typically `DEL→NMI` (Navi Mumbai) served up for a `DEL→BOM` search.
Every quote records both what was asked for and what was returned. The default view should
**exclude substituted quotes**, with a toggle to include them and a visible count. Silently
blending them would corrupt the sector series, so the UI should make the choice explicit.

---

## 6. What not to build

- No booking flow, no "find me a flight", no fare-alert signup. This is a statistical
  instrument, not a travel product.
- No live-ticking "prices updating now" animation. Collection runs **twice a day at fixed
  IST times** (00:30 and 12:30). Fixed snapshot times are a methodological requirement —
  implying continuous real-time updates would misrepresent the data.
- No map visualisation of routes unless it earns its place. A great-circle arc map looks
  impressive and communicates less than the heatmap already does.
- No blending of airline-direct and OTA series into a single average (see §3.3).
- No login. Public read-only dashboard; API keys are for API consumers, not the UI.

---

## 7. Practical notes

- **Stack:** React. Charting library is your call — the constraints are a diverging
  heatmap, a multi-series time chart with annotations, and accessible colour choices.
- **Colour:** must survive greyscale printing and colour-blind viewers. This will end up
  in a slide deck and possibly a PDF.
- **Density over whitespace.** This audience reads dense statistical tables for a living.
  A cramped-but-informative panel beats a spacious one that requires scrolling to compare.
- **Mobile:** low priority. Desktop-first, degrade to tablet. Judges and analysts are on
  laptops. Do not spend design time on a phone layout.
- **Empty-state copy matters.** "No data collected for this sector on this date" is
  informative. "No results found" is not.

---

## 8. Open questions to settle before build

1. Do we show a **confidence interval** on the index line? Statistically defensible, but
   the methodology needs to define it first. Design the space for it now, populate later.
2. Does the sector heatmap default to **month-on-month change** or **index level**?
   Recommendation: change, since that is what the colour scale is for.
3. How far back does the series go on load? Recommendation: 30 days, with a range picker —
   the brief requires at least 30 days of back-tested history.
4. Where does the **DGCA back-test comparison** live? It is required evidence but is not
   one of the four named screens. Recommendation: a section on the methodology page rather
   than a fifth dashboard tab.
