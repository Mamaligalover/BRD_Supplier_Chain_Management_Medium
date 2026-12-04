# 02 — Raw data: the "source systems" (detailed)

## Goal
One Python script, `generator/generate_raw_data.py`, that writes **8 CSV files** into `data/raw/`.
They imitate the extracts that real systems would send: the ERP (suppliers, parts, purchase
orders, shipments), the procurement team (which supplier is qualified for which part, the Tier 2
network), supplier finance / quality (monthly metrics) and a risk-intelligence feed (risk events).

The data must do two things:
1. **Tell the demo's story** — a supplier the model will flag 30 days early (`SUP-007`), a Tier 2
   supplier many Tier 1s depend on (`SUP-031`), single-sourced AOG-critical parts.
2. **Be messy on purpose** — duplicates, mixed spellings, wrong formats — so Bronze → Silver
   (step 03) has real cleaning to do, exactly like data from real systems.

## Foundry equivalent
Source systems connected with **Data Connection**; each sync lands as a **raw dataset**.
Your generator plays the role of "the outside world": it is **not** part of the pipeline.

## Why plain Python and not Spark here?
Spark is for *processing* large data. Here you *invent* ~1,500 rows with lots of rules
("SUP-031 must supply at least 6 Tier 1s"). That's ordinary programming: lists, dicts, loops.
Only the standard library is needed: `csv`, `random`, `datetime`, `pathlib`.

---

## 2.1 Python you'll use (with C# equivalents)

| Python | What it does | C# |
|---|---|---|
| `random.seed(42)` | fixes the random sequence → same "random" data every run | `new Random(42)` |
| `random.random()` | float in [0, 1) | `rnd.NextDouble()` |
| `random.randint(a, b)` | int in [a, b] — **both ends included** | `rnd.Next(a, b + 1)` |
| `random.uniform(a, b)` | float between a and b | `a + rnd.NextDouble() * (b - a)` |
| `random.choice(lst)` | one random element | `lst[rnd.Next(lst.Count)]` |
| `random.sample(lst, k)` | k **different** elements | `lst.OrderBy(_ => rnd.Next()).Take(k)` |
| `random.choices(lst, weights=[...], k=1)[0]` | weighted pick | (manual) |
| `round(x, 2)` | round to 2 decimals | `Math.Round(x, 2)` |
| `f"SUP-{i:03d}"` | zero-padded format → `SUP-007` | `$"SUP-{i:D3}"` |
| `[f(x) for x in xs if cond]` | list comprehension | `xs.Where(cond).Select(f).ToList()` |
| `{k: v for k, v in pairs}` | dict comprehension | `pairs.ToDictionary(...)` |
| `for i, x in enumerate(xs, start=1)` | index + value | `foreach` + counter |
| `date(2026, 11, 30)`, `d + timedelta(days=5)` | dates and date arithmetic | `new DateTime(...)`, `d.AddDays(5)` |
| `d.isoformat()` → `"2026-11-30"`, `d.strftime("%m/%d/%Y")` → `"11/30/2026"` | date → text | `d.ToString("yyyy-MM-dd")` |
| `dict` row: `{"SUPPLIER_ID": "SUP-001", ...}` | one record | an anonymous object / `Dictionary` |

**Why a fixed seed matters:** without `random.seed(42)` every run gives different suppliers, the
story breaks, and your demo numbers change. With it, the "random" data is identical every time —
you can delete `data/raw/` and regenerate it byte for byte.

---

## 2.2 How the script is organised

Generate **clean** data in memory first, with all the rules; **inject the mess only at the very
end**, right before writing. Why: the rules (e.g. "PO only for a qualified supplier") are easier
to apply on clean data, and the list of injected problems stays in one place — you'll check it
against Silver in step 03.

```
generator/generate_raw_data.py
  0. imports + constants + random.seed(42)
  1. helpers             write_csv, month_list, rand_date, noisy
  2. build_suppliers()             -> list of dicts
  3. build_network(suppliers)      -> list of dicts
  4. build_parts()                 -> list of dicts
  5. build_qualifications(parts, suppliers)
  6. build_purchase_orders_and_shipments(qualifications)   -> (pos, shipments)
  7. build_monthly_metrics(suppliers)
  8. build_risk_events(suppliers)
     (sections 6–8 ask profile_of(supplier_id) how each supplier behaves)
  9. inject_mess(...)              -> dirty copies + a printed list of what was injected
 10. main()                        calls everything in order, writes the 8 files
```
At the bottom:
```python
if __name__ == "__main__":
    main()
```
→ `main()` runs only when you execute the file directly, not when another file imports it.
(C#: like `static void Main` — the entry point.)

Run it as a module from `ROOT` (so `from pipeline.common import RAW, AS_OF` works):
```bash
.venv/bin/python -m generator.generate_raw_data
```
That needs `generator/__init__.py` — create it:
```bash
touch generator/__init__.py
```

---

## 2.3 Section 0 — imports and constants

```python
import csv
import random
from datetime import date, timedelta

from pipeline.common import RAW, AS_OF

random.seed(42)

AS_OF_DATE = date.fromisoformat(AS_OF)                 # date(2026, 11, 30)
MONTHS = [...]                                         # "2025-12" ... "2026-11" (12 items) — build with month_list()

REGIONS = ["North America", "Europe", "Asia-Pacific", "Latin America", "Middle East & Africa"]
COUNTRIES = {
    "North America": ["USA", "Canada", "Mexico"],
    "Europe": ["Germany", "France", "United Kingdom", "Italy", "Spain"],
    "Asia-Pacific": ["Japan", "South Korea", "India", "Singapore", "Australia"],
    "Latin America": ["Brazil", "Chile", "Argentina"],
    "Middle East & Africa": ["United Arab Emirates", "Israel", "South Africa", "Morocco"],
}
CATEGORIES = ["Avionics", "Aerostructures", "Engines & Propulsion",
              "Landing Gear", "Hydraulics", "Electrical & Wiring"]
```
Plus the **story constants** — write them as named constants, not magic strings in the middle
of the code:
```python
STORY_TRENDING = "SUP-007"       # MEDIUM today, projected HIGH
HUB_TIER2 = "SUP-031"            # used by >= 6 Tier 1 suppliers, HIGH risk
HUB2_TIER2 = "SUP-034"           # used by >= 4 Tier 1 suppliers
HIGH_RISK = {"SUP-003", "SUP-012", "SUP-019", "SUP-031"}
MEDIUM_RISK = {"SUP-005", "SUP-010", "SUP-015", "SUP-022", "SUP-028", "SUP-034", "SUP-037"}
# everyone else is LOW
```
and a helper `profile_of(supplier_id)` returning `"TRENDING"`, `"HIGH"`, `"MEDIUM"` or `"LOW"`.
Every later section asks this function how a supplier should behave — one source of truth.

---

## 2.4 Section 1 — helpers

### `write_csv(name, header, rows)`
Writes `data/raw/<name>.csv`.
```python
def write_csv(name: str, header: list[str], rows: list[dict]) -> None:
    RAW.mkdir(parents=True, exist_ok=True)           # create data/raw if missing
    path = RAW / f"{name}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)
    print(f"raw/{name}.csv: {len(rows)} rows")
```
- `with open(...) as f:` closes the file automatically at the end of the block
  (C#: `using var f = File.CreateText(path);`).
- `newline=""` — required by the `csv` module on every OS, otherwise you can get blank lines.
- `DictWriter` writes dicts; keys must match `fieldnames`. A missing key → empty cell,
  `None` → empty cell (that's how you'll create "missing values").

### `month_list(end: date, n: int) -> list[str]`
Returns the last `n` months ending at `end`, as `"YYYY-MM"`, oldest first. For
`(date(2026,11,30), 12)` → `["2025-12", ..., "2026-11"]`.
Hint: start from `(end.year, end.month)` and step back one month at a time
(`month - 1`, and when it reaches 0 → `month = 12`, `year - 1`), then reverse the list.

### `rand_date(start: date, end: date) -> date`
A random day between `start` and `end`:
`start + timedelta(days=random.randint(0, (end - start).days))`.
(`end - start` is a `timedelta`; `.days` is its length in days.)

### `noisy(value, spread, low, high)`
`value + random.uniform(-spread, spread)`, clamped between `low` and `high`
(`max(low, min(high, x))`). Used for "small month-to-month noise" in metrics.

---

## 2.5 Section 2 — `suppliers.csv` (40 suppliers)

Columns: `SUPPLIER_ID, SUPPLIER_NAME, TIER, REGION, COUNTRY, CATEGORY, QUALIFICATION_STATUS, ANNUAL_SPEND_USD`

| Column | Rule |
|---|---|
| `SUPPLIER_ID` | `SUP-001 … SUP-040` (`f"SUP-{i:03d}"`) |
| `TIER` | `1` for SUP-001…025, `2` for SUP-026…040 |
| `CATEGORY` | `CATEGORIES[(i - 1) % 6]` → spreads evenly; **SUP-007 → Avionics** (check it!) |
| `REGION` | `random.choice(REGIONS)` |
| `COUNTRY` | `random.choice(COUNTRIES[region])` — country must belong to the region |
| `SUPPLIER_NAME` | unique; combine a prefix and a suffix list (below). Keep a `set` of used names and retry on duplicates |
| `QUALIFICATION_STATUS` | `QUALIFIED` for most; HIGH-profile → `PROBATION`; one LOW supplier → `CONDITIONAL`; one Tier 2 → `DISQUALIFIED` |
| `ANNUAL_SPEND_USD` | Tier 1: `round(random.uniform(500_000, 40_000_000), 2)`; Tier 2: **empty** (`None`) — we don't buy from Tier 2 directly |

Name lists (data, not logic — copy them):
```python
NAME_PREFIX = ["Aero", "Titan", "Vector", "Meridian", "Apex", "Nimbus", "Orion", "Falcon",
               "Stratos", "Helix", "Quantum", "Zenith", "Corvid", "Polaris", "Vantage", "Kestrel"]
NAME_SUFFIX = ["Dynamics", "Precision", "Systems", "Components", "Aerospace", "Technologies",
               "Industries", "Manufacturing", "Avionics", "Structures"]
```
`f"{random.choice(NAME_PREFIX)} {random.choice(NAME_SUFFIX)}"` → `"Orion Precision"`.

`1_000_000` — Python lets you put `_` in numbers for readability (C#: `1_000_000` too).

---

## 2.6 Section 3 — `supplier_network.csv` (Tier 1 → Tier 2)

Columns: `TIER1_SUPPLIER_ID, TIER2_SUPPLIER_ID, COMPONENT_SUPPLIED`

Rules, in this order:
1. **Forced links first (the story):** pick 7 Tier 1 suppliers with
   `random.sample(tier1_ids, 7)` and link each to `SUP-031`; pick 4 **others** and link them to
   `SUP-034`. **SUP-007 must be among the SUP-031 users** (so its risk also travels through the
   hub) — add it if `sample` didn't pick it.
2. **Fill the rest:** every Tier 1 ends with **1 to 3** Tier 2 links in total. For each Tier 1,
   `target = random.randint(1, 3)`; while it has fewer links than `target`, add a random Tier 2
   it isn't linked to yet.
3. No duplicate pairs. Easiest: keep a `set` of `(tier1, tier2)` tuples and check before adding.
   (C#: `HashSet<(string, string)>`.)

`COMPONENT_SUPPLIED`: `random.choice(COMPONENTS)` with
```python
COMPONENTS = ["Machined brackets", "PCB assemblies", "Titanium forgings", "Wiring harness sub-assemblies",
              "Hydraulic seals", "Composite layups", "Fasteners", "Castings", "Sensors", "Bearings"]
```
Expected: ~45–60 rows, `SUP-031` appears ≥ 7 times, `SUP-034` ≥ 4 times.

---

## 2.7 Section 4 — `parts.csv` (60 parts)

Columns: `PART_NUMBER, PART_NAME, CATEGORY, CRITICALITY, UNIT_COST_USD`

- `P-0001 … P-0060` → `f"P-{i:04d}"`. **10 parts per category**: parts 1–10 Avionics,
  11–20 Aerostructures, … (`CATEGORIES[(i - 1) // 10]` — `//` is integer division, C# `/` on ints).
- `PART_NAME`: from the list below, in order within the category.
- `CRITICALITY` (clean values: `AOG-Critical`, `Critical`, `Standard`):
  `random.choices(["AOG-Critical", "Critical", "Standard"], weights=[25, 35, 40], k=1)[0]`.
  **Force P-0001 and P-0002 to `AOG-Critical`** — they become SUP-007's single-source parts.
- `UNIT_COST_USD`: depends on criticality — AOG: 20,000–400,000; Critical: 2,000–60,000;
  Standard: 50–5,000. `round(random.uniform(a, b), 2)`.

```python
PART_NAMES = {
    "Avionics": ["Flight Control Computer", "Air Data Module", "Inertial Reference Unit",
                 "Display Unit", "Radio Altimeter", "Weather Radar Processor", "FMS Card",
                 "Autopilot Servo", "Transponder", "Cockpit Voice Recorder"],
    "Aerostructures": ["Wing Rib Assembly", "Fuselage Frame", "Spar Cap", "Floor Beam",
                       "Door Surround", "Nacelle Fairing", "Stringer Set", "Bulkhead",
                       "Flap Track", "Access Panel"],
    "Engines & Propulsion": ["Fan Blade", "HP Turbine Disk", "Fuel Nozzle", "Combustor Liner",
                             "Gearbox Housing", "Oil Pump", "Thrust Reverser Actuator",
                             "Compressor Vane", "Engine Mount", "Bleed Valve"],
    "Landing Gear": ["Main Gear Strut", "Nose Gear Actuator", "Brake Assembly", "Wheel Hub",
                     "Steering Collar", "Retraction Actuator", "Torque Link", "Shock Absorber",
                     "Uplock Mechanism", "Axle"],
    "Hydraulics": ["Hydraulic Pump", "Accumulator", "Servo Valve", "Reservoir",
                   "Pressure Transducer", "Filter Manifold", "Check Valve", "Hose Assembly",
                   "Priority Valve", "Heat Exchanger"],
    "Electrical & Wiring": ["Main Wiring Harness", "Generator Control Unit", "Circuit Breaker Panel",
                            "Battery Charger", "Power Distribution Unit", "Connector Kit",
                            "Bonding Strap Set", "Lighting Controller", "Starter Generator",
                            "Bus Bar"],
}
```

---

## 2.8 Section 5 — `part_qualifications.csv` (who may make which part)

Columns: `PART_NUMBER, SUPPLIER_ID, IS_PRIMARY, LEAD_TIME_DAYS, UNIT_COST_USD`

This table creates the `QUALIFIED_FOR` links of the ontology — it's what makes a part
**single-source** (exactly one row) or **multi-source** (2–3 rows).

For each part:
1. Candidates = **Tier 1** suppliers in the **same category** (Tier 2 never appear here).
2. Number of qualified suppliers: `random.choices([1, 2, 3], weights=[40, 40, 20], k=1)[0]`
   (capped at the number of candidates).
3. **Story overrides** (apply before the random choice):
   - `P-0001`, `P-0002` → exactly **one** supplier: `SUP-007`.
   - Make sure **at least 4 AOG-Critical parts in total** are single-sourced (P-0001, P-0002 +
     at least 2 more). Check after the loop; if fewer, turn some AOG multi-source parts into
     single-source by keeping only their primary.
4. Pick the suppliers with `random.sample(candidates, n)`; the **first** is the primary
   (`IS_PRIMARY = "Y"`), the others `"N"`.
5. `LEAD_TIME_DAYS`: primary `random.randint(20, 120)`; alternates = primary × `uniform(1.1, 1.6)`,
   rounded, max 180 (alternates are usually slower).
6. `UNIT_COST_USD`: primary = part cost × `uniform(0.95, 1.05)`; alternates = primary ×
   `uniform(1.05, 1.25)` (usually more expensive). Round to 2 decimals.
7. **After all parts:** every Tier 1 supplier must appear **at least once** (otherwise disrupting
   it affects nothing in the simulator). Check with a `set` of used supplier ids; for any missing
   one, add it as an extra **alternate** (`"N"`) on a part of its category.

Expected: ~100–115 rows; ~24 parts with exactly one row.

---

## 2.9 Section 6 — `purchase_orders.csv` + `shipments.csv`

Generated together because a shipment's dates depend on its PO.

### Purchase orders — columns
`PO_NUMBER, SUPPLIER_ID, PART_NUMBER, ORDER_DATE, QUANTITY, UNIT_PRICE_USD, STATUS`

Create **400** POs. For each:
- `q = random.choice(qualifications)` → supplier, part, lead time, cost. (Only qualified pairs!)
- `PO_NUMBER = f"PO-{i:05d}"`
- `ORDER_DATE = rand_date(date(2025, 12, 1), AS_OF_DATE)`
- `QUANTITY`: expensive parts → small quantities: cost > 50,000 → 1–4; > 2,000 → 5–40; else 20–500.
- `UNIT_PRICE_USD = round(q cost × uniform(0.97, 1.05), 2)`

### Shipment dates — the realistic part
```
promised_date  = order_date + lead_time_days
ship_date      = promised_date − randint(3, 10)              (transit time)
delay_days     = lateness(supplier, order_date)              (0 when on time)
delivered_date = promised_date + delay_days
```
`lateness(supplier, order_date)` uses the supplier's profile:

| Profile | Chance of being late | Days late when late |
|---|---|---|
| LOW | 10% | 1–5 |
| MEDIUM | 30% | 3–15 |
| HIGH | 60% | 7–40 |
| TRENDING (SUP-007) | 10% if ordered before 2026-06-01, else 50% | 5–25 |

### Status follows from the dates (not random!)
Compare with `AS_OF_DATE`:
| Condition | PO `STATUS` | Shipment |
|---|---|---|
| `delivered_date <= AS_OF` | `RECEIVED` | row with `STATUS = DELIVERED`, all dates |
| `ship_date <= AS_OF < delivered_date` | `SHIPPED` | row with `STATUS = IN_TRANSIT`, `DELIVERED_DATE` **empty** |
| `ship_date > AS_OF` | `OPEN` | **no shipment row** (not shipped yet) |
| 3% of POs at random | `CANCELLED` | no shipment row |

Why derive status from dates? Because that's how real data behaves — and it keeps the numbers
consistent with "as of 2026-11-30" (Lesson 5's `AS_OF` idea).

### Shipments — columns
`SHIPMENT_ID, PO_NUMBER, SHIP_DATE, PROMISED_DATE, DELIVERED_DATE, STATUS`
`SHIPMENT_ID = f"SH-{i:05d}"`, numbered in the order you create them. Dates as `d.isoformat()`.

Expected: 400 POs, ~280–330 shipments.

---

## 2.10 Section 7 — `supplier_monthly_metrics.csv` (the model's input)

Columns: `SUPPLIER_ID, MONTH, FINANCIAL_HEALTH_SCORE, ON_TIME_RATE, QUALITY_PPM`
→ 40 suppliers × 12 months = **480 rows**.

These values decide the risk score in step 04. They are **pre-checked** against the risk formula
in ARCHITECTURE.md §4 — use them as given.

### Profile baselines (add noise every month)
| Profile | Financial health | On-time rate | Quality PPM | → score ≈ |
|---|---|---|---|---|
| LOW | 75 | 0.95 | 800 | 14 |
| MEDIUM | 45 | 0.80 | 3000 | 42 |
| HIGH | 20 | 0.60 | 5200 | 75 |

Noise per month: health `noisy(base, 2, 0, 100)`, on-time `noisy(base, 0.01, 0, 1)`,
PPM `noisy(base, 150, 0, 9000)`. Round: health to 1 decimal, on-time to 3, PPM to int.

### SUP-007 — exact values, **no noise** (this is the predictive story)
Dec 2025 – May 2026: health 62, on-time 0.90, PPM 2200 (→ score ≈ 28). Then:

| Month | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 | 2026-11 |
|---|---|---|---|---|---|---|
| Financial health | 58 | 51 | 44 | 37 | 30 | 22 |
| On-time rate | 0.85 | 0.80 | 0.76 | 0.71 | 0.67 | 0.62 |
| Quality PPM | 2500 | 2900 | 3300 | 3800 | 4200 | 4600 |
| ≈ Score (with the events below) | 35 | 41 | 48 | 53 | 60 | 66 |

→ current 66 (MEDIUM), slope ≈ +6.25/month, projected ≈ 72 (HIGH) → `trending_to_high = true`.
Store these in a dict `{"2026-06": (58, 0.85, 2500), ...}` and look them up by month.

---

## 2.11 Section 8 — `risk_events.csv` (risk-intelligence feed)

Columns: `RISK_EVENT_ID, SUPPLIER_ID, EVENT_TYPE, SEVERITY, EVENT_DATE, DESCRIPTION`

Severity weights used by the model: LOW 1 · MEDIUM 2 · HIGH 4 · CRITICAL 8.
The model's "weighted events per month" = the sum of weights of that supplier's events in that
month. Generate events **per supplier, per month** to hit these targets:

| Profile | Events each month | ≈ weight/month |
|---|---|---|
| LOW | 10% chance of one LOW | ~0 |
| MEDIUM | one MEDIUM, plus a LOW with 50% chance | ~3 |
| HIGH | one CRITICAL + one MEDIUM | 10 |
| SUP-007 Dec–May | one MEDIUM | 2 |
| SUP-007 Jun, Jul | one HIGH | 4 |
| SUP-007 Aug, Sep | one HIGH + one LOW | 5 |
| SUP-007 Oct, Nov | one HIGH + one MEDIUM | 6 |

- `EVENT_DATE`: a random day inside that month (day 1–28 is always valid).
- `EVENT_TYPE`: `random.choice(["FINANCIAL", "QUALITY", "DELIVERY", "GEOPOLITICAL", "CAPACITY", "CYBER"])`;
  for SUP-007 prefer `FINANCIAL` and `DELIVERY` (it matches its metrics — a good detail to point at).
- `DESCRIPTION`: a short sentence from a small template dict per type, e.g.
  `FINANCIAL → "Credit rating downgraded by agency"`, `DELIVERY → "Repeated missed ship dates on open orders"`.
- `RISK_EVENT_ID = f"RE-{i:04d}"`, numbered after sorting all events by date (so ids grow with time).

Expected: ~300 events (the walkthrough code produces 298).

---

## 2.12 Section 9 — make it messy: `inject_mess(...)`

Work on **copies** of the clean lists (`[dict(r) for r in rows]` — copies each dict; a plain
`list(rows)` would copy the list but share the same dicts, and you'd dirty the clean data too).
Use `random` (still seeded, so the mess is reproducible). Print one line per injected problem:
`print("MESS suppliers: 2 duplicate rows (SUP-004, SUP-018)")` — this printed list is your
**checklist for step 03**.

| File | Inject exactly this |
|---|---|
| suppliers | append **2 exact duplicates** of existing rows; add leading/trailing spaces to **3** names (`"  Orion Precision "`); change region of 3 rows to `north america`, `EMEA` (means Middle East & Africa), `APAC` |
| parts | criticality of 4 rows → `AOG Critical`, `aog-critical`, `CRITICAL`, `std`; one `UNIT_COST_USD` → `TBD` |
| part_qualifications | `IS_PRIMARY` written as `yes` / `1` / `n` in some rows (keep meaning!); append **1 row** with `SUPPLIER_ID = SUP-999` (doesn't exist) |
| purchase_orders | ~10% of `ORDER_DATE` as `MM/DD/YYYY` (`strftime("%m/%d/%Y")`); **3 rows** with `QUANTITY` 0 or negative; ~10% of `UNIT_PRICE_USD` as text like `"$1,250.00"` (`f"${price:,.2f}"`) |
| shipments | **2 rows** where `DELIVERED_DATE` is before `SHIP_DATE`; `STATUS` in mixed case (`Delivered`, `in transit`) for ~20% |
| supplier_monthly_metrics | ~5% of `ON_TIME_RATE` as a percent (`92.0` instead of `0.92`); **6 cells** emptied (`None`) — but **never** SUP-007's values (the story must survive) |
| risk_events | severity written as `Sev-3`, `high`, `H`, `crit` in some rows (keep meaning!); append **1 event** for `SUP-777` (doesn't exist) |

Format note: `f"${price:,.2f}"` → `,` adds thousands separators, `.2f` two decimals.

---

## 2.13 Section 10 — `main()`

```python
def main():
    suppliers = build_suppliers()
    network = build_network(suppliers)
    parts = build_parts()
    quals = build_qualifications(parts, suppliers)
    pos, shipments = build_purchase_orders_and_shipments(quals)
    metrics = build_monthly_metrics(suppliers)
    events = build_risk_events(suppliers)
    dirty = inject_mess(suppliers, network, parts, quals, pos, shipments, metrics, events)
    write_csv("suppliers", SUPPLIER_COLS, dirty["suppliers"])
    ...                                         # one write_csv per file
```
Define each `..._COLS` list as a constant next to its builder — the header order of the CSV.

---

## 2.14 Run it

```bash
cd ~/BRD_Supplier_Chain_Management_Medium
.venv/bin/python -m generator.generate_raw_data
```
- `-m generator.generate_raw_data` = run the module `generate_raw_data` inside the package
  `generator` (no `.py`). Python starts from `ROOT`, so `from pipeline.common import RAW` works.

```bash
wc -l data/raw/*.csv
```
- `wc -l` counts lines per file (header included); `*.csv` = every CSV in the folder.

```bash
head -5 data/raw/suppliers.csv
```
- Prints the first 5 lines — check the header and a few rows look right.

---

## 2.15 Write a checker: `generator/check_raw_data.py`

Don't trust the generator — **prove** the story is in the data. Write a second small script that
reads the CSVs back with `csv.DictReader` (each row becomes a dict) and prints these checks.
New tool: `collections.Counter` counts things (C#: `GroupBy(x => x).ToDictionary(g => g.Key, g => g.Count())`).

```python
from collections import Counter
rows = list(csv.DictReader(open(RAW / "supplier_network.csv", encoding="utf-8")))
users = Counter(r["TIER2_SUPPLIER_ID"] for r in rows)
print("SUP-031 used by", users["SUP-031"], "Tier 1 suppliers")
```

Checks to print (expected results on the right):

| Check | Expected |
|---|---|
| data rows in suppliers.csv | 42 (40 + 2 duplicates) |
| distinct `SUPPLIER_ID` | 40 |
| SUP-007 tier and category | `1`, `Avionics` |
| Tier 1s that use SUP-031 / SUP-034 | ≥ 7 / ≥ 4, and SUP-031's users include SUP-007 |
| parts with exactly 1 qualification row (ignore the SUP-999 row) | ~24 |
| AOG-Critical parts among them | ≥ 4, including P-0001 and P-0002 (supplier SUP-007) |
| every Tier 1 has ≥ 1 qualification | `True` |
| purchase_orders rows | 400 |
| metrics rows | 480 |
| SUP-007 metrics for 2026-11 | `22`, `0.62`, `4600` |
| risk events of SUP-007 in 2026-11 (severities) | `HIGH`, `MEDIUM` |

## Checkpoint
```bash
.venv/bin/python -m generator.generate_raw_data
.venv/bin/python -m generator.check_raw_data
```
All checks pass. Then prove reproducibility:
```bash
md5 data/raw/*.csv > /tmp/raw1.txt
.venv/bin/python -m generator.generate_raw_data
md5 data/raw/*.csv > /tmp/raw2.txt
diff /tmp/raw1.txt /tmp/raw2.txt && echo "identical"
```
- `md5` computes a fingerprint of each file; identical content → identical fingerprint.
- `>` saves the output to a file; `diff` compares two files and prints nothing when they're equal.
- `&&` runs `echo` only if `diff` succeeded (found no difference).

Expected: `identical`. If not, something uses randomness **before** `random.seed(42)` or uses a
non-seeded source (e.g. `date.today()`, `set` iteration order of strings — sort sets before
picking from them: `random.choice(sorted(my_set))`).

Commit:
```bash
git add generator data/raw
git commit -m "Raw data generator with demo story and injected data-quality issues"
git push
```
Should `data/raw/*.csv` be committed? Yes for this project: they're small, and having them in git
means anyone can run the pipeline without running the generator. (They're not in `.gitignore`.)

Tell me "verifică pasul 2" and I'll run your checker and look at the files.
