# 04 — Gold layer and the risk model

## Goal
Business-ready Gold tables that the ontology and the dashboard read directly, including the
predictive risk score (`risk-v1`) with 12 months of history.
Covers the data behind FR-01.1–01.5, FR-02, FR-03.2–03.4, FR-04.1, FR-04.5.

## Foundry equivalent
Gold = *ontology-backing datasets*. The risk model = a **Model Studio** model whose output dataset
backs the `riskScore` property and the score time series.

## 4.1 `pipeline/risk_model.py` (run this before the other Gold jobs)

### Input
`silver/supplier_monthly_metrics` + `silver/risk_events` (aggregated per supplier and month).

### Step A — weighted risk events per supplier-month
- `month` = `date_format(event_date, "yyyy-MM")`
- severity weight with `F.when`: LOW 1, MEDIUM 2, HIGH 4, CRITICAL 8
- `groupBy("supplier_id", "month").agg(sum(weight).alias("weighted_events"))`
- **left join** onto the metrics (months with no events must stay, with `fillna(0)`)

### Step B — monthly score (formula in ARCHITECTURE.md §4)
Write it as one `withColumn("risk_score", ...)` using `F.least(x, F.lit(1))` for the `min(…, 1)`
parts, then `F.round(…, 1)`. Missing inputs (metrics with NULL) → use `coalesce` with a neutral
value (health 70, on-time 0.9, ppm 1000) and add a column `imputed = true` so it's visible.

### Step C — trend (least-squares slope over the last 6 months)
For each supplier, number the last 6 months `x = 1…6` and let `y` = score:
```
slope = (n·Σxy − Σx·Σy) / (n·Σx² − (Σx)²)
```
How, in Spark:
1. filter `month >= "2026-06"` (the last 6 months)
2. add `x` with a **window function** — new technique:
   ```python
   from pyspark.sql.window import Window
   w = Window.partitionBy("supplier_id").orderBy("month")
   df = df.withColumn("x", F.row_number().over(w))
   ```
   (C#: `.GroupBy(s => s.SupplierId).SelectMany(g => g.OrderBy(m => m.Month).Select((m, i) => …))`)
3. `groupBy("supplier_id").agg(count, sum(x), sum(y), sum(x*y), sum(x*x))`, then the formula.

### Step D — current snapshot per supplier
Latest month's score (2026-11) + slope →
`risk_level`, `risk_trend` (= slope, rounded), `projected_risk_score_30d` (clamped 0–100 with
`F.greatest`/`F.least`), `trending_to_high`, `model_version = MODEL_VERSION`.
Hint for "latest month per supplier": another window with `row_number()` ordered by `month` desc,
keep `rn == 1`.

### Outputs
- `gold/supplier_score_history` — supplier_id, month, risk_score, financial_health, on_time_rate,
  quality_ppm, weighted_events, model_version, snapshot_id (`concat_ws("-", supplier_id, month)`)
- `gold/supplier_risk_current` — supplier_id, risk_score, risk_level, risk_trend,
  projected_risk_score_30d, trending_to_high, financial_health, on_time_rate, quality_ppm, model_version

## 4.2 `pipeline/gold.py` — the other Gold tables

| Gold table | Built from | What it adds | Used by |
|---|---|---|---|
| `suppliers` | silver suppliers ⋈ supplier_risk_current ⋈ spend (POs, last 12 months) ⋈ tier-2 dependents | one row per supplier with every property the `Supplier` object needs, incl. `tier2_dependents` (count of Tier 1s sourcing from it; 0 for Tier 1) | ontology |
| `supplier_network` | silver supplier_network | + `tier2_dependents` (how many Tier 1s use each Tier 2) | ontology, FR-02 |
| `parts` | silver parts ⋈ qualifications ⋈ supplier_risk_current | `qualified_supplier_count`, `is_single_source`, `primary_supplier_id`, `primary_supplier_risk_level`, `at_risk` | ontology, FR-04 |
| `part_qualifications` | silver part_qualifications | as-is, clean (link properties) | ontology `QUALIFIED_FOR` |
| `purchase_orders` | silver POs | `amount = quantity × unit_price`, `category` of the part | ontology, FR-01.4 |
| `shipments` | silver shipments ⋈ POs | `days_late`, `is_late` (Lesson 5 logic, with AS_OF) | ontology |
| `risk_events` | silver risk_events | `source = "FEED"` | ontology |
| `network_risk_trend` | supplier_score_history ⋈ suppliers (region) | avg score per **month × region** | FR-01.5 |

**`at_risk` definition (write it down, you'll explain it in the demo):** a part is at risk when its
primary supplier is HIGH risk **or** trending to high, **or** it is single-source and its only
supplier is MEDIUM or worse.

**Why compute `is_single_source` in Gold and not in Cypher at query time?** Filters and KPI cards
read it constantly; precomputing keeps the API fast (BRD NFR *Performance*: < 2 s on filter).

## 4.3 `pipeline/run_pipeline.py`
Calls, in order: `bronze.main()` → `silver.main()` → `risk_model.main()` → `gold.main()`,
printing a timing line per stage. One SparkSession shared by all (pass it as a parameter).
Later (step 05) you'll add `load_ontology.main()` at the end, so one command refreshes everything.

## Checkpoint
```bash
JAVA_HOME=/opt/homebrew/opt/openjdk@21 .venv/bin/python -m pipeline.run_pipeline
```
Then verify (small script or `pyspark` shell):
- `gold/supplier_risk_current`: 40 rows; the story supplier (e.g. SUP-007) is MEDIUM with
  `trending_to_high = true`; 3–4 suppliers HIGH
- `gold/supplier_score_history`: 480 rows, `model_version = risk-v1` everywhere
- `gold/parts`: ~24 rows with `is_single_source = true`, ≥ 4 of them AOG_CRITICAL
- `gold/supplier_network`: SUP-031 has `tier2_dependents >= 6`
If the story supplier is not "trending to high", tune the generator (step 02), not the model.
Commit: `"Gold layer and risk model risk-v1"`.
