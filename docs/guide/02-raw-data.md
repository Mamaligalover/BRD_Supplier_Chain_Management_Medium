# 02 — Raw data: the "source systems"

## Goal
A script `generator/generate_raw_data.py` that writes 8 CSV files to `data/raw/`, imitating
extracts from the ERP, procurement, supplier-finance and risk-intelligence systems.
The data must tell a **story** the demo can show (concentration risk, a supplier trending toward
high risk, single-sourced AOG parts) and must be **messy** so Silver has real work to do.

## Foundry equivalent
Source systems connected with **Data Connection**; their syncs land as raw datasets.

## Rules for the generator
- Python standard library only (`csv`, `random`, `datetime`). **No Spark here** — this is not
  part of the pipeline, it's a stand-in for the outside world.
- `random.seed(42)` at the top → the same data every run (reproducible demo).
- Write a small helper `write_csv(name, header, rows)`.
- Generate in dependency order: regions/categories (constants) → suppliers → network → parts →
  qualifications → POs → shipments → monthly metrics → risk events.

## Reference values (constants at the top of the script)

```
REGIONS    = North America, Europe, Asia-Pacific, Latin America, Middle East & Africa
CATEGORIES = Avionics, Aerostructures, Engines & Propulsion, Landing Gear, Hydraulics,
             Electrical & Wiring
MONTHS     = 2025-12 … 2026-11   (12 months, as-of 2026-11-30)
```

## The 8 files

### 1. `suppliers.csv` — 40 rows (+ duplicates)
`SUPPLIER_ID, SUPPLIER_NAME, TIER, REGION, COUNTRY, CATEGORY, QUALIFICATION_STATUS, ANNUAL_SPEND_USD`
- `SUP-001 … SUP-025` → Tier 1; `SUP-026 … SUP-040` → Tier 2.
- Names: combine a word list (`Aero`, `Titan`, `Vector`, `Meridian`, `Apex` …) with a suffix
  (`Dynamics`, `Precision`, `Systems`, `Components` …). Must be unique.
- `QUALIFICATION_STATUS`: QUALIFIED (most), CONDITIONAL, PROBATION, DISQUALIFIED (1–2).
- `ANNUAL_SPEND_USD`: Tier 1 between 0.5M and 40M; Tier 2 empty (we don't buy from them directly).
- Country must match region (keep a dict `REGION → [countries]`).

### 2. `supplier_network.csv` — Tier 1 → Tier 2 links
`TIER1_SUPPLIER_ID, TIER2_SUPPLIER_ID, COMPONENT_SUPPLIED`
- Each Tier 1 sources from 1–3 Tier 2 suppliers.
- **Story — concentration risk**: make `SUP-031` a sub-supplier of at least **6** Tier 1 suppliers,
  and `SUP-034` of at least **4**. (Two Tier 1s depending on the same Tier 2 is exactly what the
  BRD says goes undetected today.)

### 3. `parts.csv` — 60 parts
`PART_NUMBER, PART_NAME, CATEGORY, CRITICALITY, UNIT_COST_USD`
- `P-0001 … P-0060`. Criticality: ~25% `AOG-Critical`, ~35% `Critical`, ~40% `Standard`.
- Names per category (e.g. Avionics → "Flight Control Computer", "Air Data Module" …).

### 4. `part_qualifications.csv` — which supplier may make which part
`PART_NUMBER, SUPPLIER_ID, IS_PRIMARY, LEAD_TIME_DAYS, UNIT_COST_USD`
- Only Tier 1 suppliers, in the **same category** as the part. Every Tier 1 supplier must be
  qualified for **at least one** part (otherwise disrupting it affects nothing).
- ~40% of parts have exactly **1** qualified supplier (single-source); the rest 2–3.
- Exactly one row per part has `IS_PRIMARY = Y`.
- Lead time 20–180 days; alternates usually slower and 5–25% more expensive than the primary.
- **Story**: at least 4 `AOG-Critical` parts must be single-sourced, and at least 2 of those must
  belong to the supplier you'll make "trending to high" (below).

### 5. `purchase_orders.csv` — ~400 rows
`PO_NUMBER, SUPPLIER_ID, PART_NUMBER, ORDER_DATE, QUANTITY, UNIT_PRICE_USD, STATUS`
- Only (supplier, part) pairs that exist in `part_qualifications`.
- Dates spread over the 12 months. STATUS: OPEN, SHIPPED, RECEIVED, CANCELLED.

### 6. `shipments.csv` — one per non-cancelled, non-open PO
`SHIPMENT_ID, PO_NUMBER, SHIP_DATE, PROMISED_DATE, DELIVERED_DATE, STATUS`
- `PROMISED_DATE = ORDER_DATE + lead time`. Delivered late more often for risky suppliers.
- STATUS: IN_TRANSIT (no delivered date) or DELIVERED.

### 7. `supplier_monthly_metrics.csv` — 40 suppliers × 12 months = 480 rows
`SUPPLIER_ID, MONTH, FINANCIAL_HEALTH_SCORE, ON_TIME_RATE, QUALITY_PPM`
- Financial health 0–100, on-time 0–1, PPM 0–8000.
- Give each supplier a baseline and add small noise month to month.
- **Story — predictive signal**: one Tier 1 supplier, `SUP-007`, deteriorates steadily over the
  last 6 months so its *current* score is still MEDIUM but its *projected* score crosses 70.
  This is the supplier you point at in the demo ("the model warned us 30 days early").
- Make 3–4 suppliers clearly HIGH and most LOW/MEDIUM.

**Use these input profiles** — they are checked against the risk-model formula in
ARCHITECTURE.md §4 (score ≈ the last column). Add a little noise (± 2 health, ± 0.01 on-time)
to everything **except** SUP-007's last 6 months.

| Profile | Financial health | On-time rate | Quality PPM | Weighted events / month | ≈ Score |
|---|---|---|---|---|---|
| LOW (most suppliers) | 75 | 0.95 | 800 | 0–1 | 14 |
| MEDIUM | 45 | 0.80 | 3000 | 3 | 42 |
| HIGH (3–4 suppliers) | 20 | 0.60 | 5200 | 10 | 75 |

SUP-007, month by month (Dec 2025–May 2026 stable at health 62 / on-time 0.90 / PPM 2200 /
events 2 → ≈ 28):

| Month | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 | 2026-11 |
|---|---|---|---|---|---|---|
| Financial health | 58 | 51 | 44 | 37 | 30 | 22 |
| On-time rate | 0.85 | 0.80 | 0.76 | 0.71 | 0.67 | 0.62 |
| Quality PPM | 2500 | 2900 | 3300 | 3800 | 4200 | 4600 |
| Weighted events | 4 | 4 | 5 | 5 | 6 | 6 |
| ≈ Score | 35 | 41 | 48 | 53 | 60 | 66 |

→ current 66 (MEDIUM), slope ≈ +6.2/month, projected ≈ 72 (HIGH) → `trending_to_high = true`.
"Weighted events" come from `risk_events.csv` (step 8 below): give SUP-007 one HIGH event
(weight 4) in Jun and Jul, HIGH + LOW (5) in Aug and Sep, HIGH + MEDIUM (6) in Oct and Nov.

### 8. `risk_events.csv` — ~80 rows
`RISK_EVENT_ID, SUPPLIER_ID, EVENT_TYPE, SEVERITY, EVENT_DATE, DESCRIPTION`
- Types: FINANCIAL, QUALITY, DELIVERY, GEOPOLITICAL, CAPACITY, CYBER.
- More and more severe events for the HIGH suppliers and for `SUP-031` (a Tier 2 —
  risk travels up the network).

## Make it messy (Silver will fix these — keep a list!)
Inject on purpose, and write each one down in a comment at the top of the generator:

| File | Problem to inject |
|---|---|
| suppliers | 2 exact duplicate rows; names with leading/trailing spaces; region spelled `north america`, `EMEA` (should be Middle East & Africa), `APAC` |
| parts | criticality written `AOG Critical`, `aog-critical`, `CRITICAL`, `std`; one `UNIT_COST_USD` = `TBD` |
| part_qualifications | `IS_PRIMARY` as `Y`/`N`/`yes`/`1`; one row pointing to a non-existent supplier `SUP-999` |
| purchase_orders | dates in two formats (`2026-03-14` and `03/14/2026`); 3 rows with `QUANTITY` ≤ 0; amounts with `$` and commas in `UNIT_PRICE_USD` (`"$1,250.00"`) |
| shipments | `DELIVERED_DATE` before `SHIP_DATE` in 2 rows; status in mixed case |
| supplier_monthly_metrics | `ON_TIME_RATE` sometimes as percent (`92`) instead of fraction (`0.92`); a few missing values |
| risk_events | severity `Sev-3`/`high`/`H`; 1 event for a supplier that doesn't exist |

## Checkpoint
```bash
cd ~/BRD_Supplier_Chain_Management_Medium && .venv/bin/python generator/generate_raw_data.py
wc -l data/raw/*.csv
```
Expect roughly: suppliers 43 (40 + 2 dupes + header), network ~45, parts 61, qualifications ~110,
POs ~400, shipments ~330, metrics 481, risk events ~80. Run it twice: files must be identical
(`md5 data/raw/*.csv` before/after). Commit: `"Raw data generator"`.
