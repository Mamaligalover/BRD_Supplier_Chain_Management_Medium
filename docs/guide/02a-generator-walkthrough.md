# 02a — `generate_raw_data.py`, line by line

This is the complete generator for step 02, explained line by line. It has been run and checked:
it produces all 8 files, the demo story is in the data (verified with the risk-model formula),
and two runs produce byte-identical files.

## How to use this document
- **Type the code yourself** — don't copy-paste. Typing is how the syntax sticks.
- Go **section by section** (0 → 10). Each section ends with a **"Run it now"** box: a temporary
  `main()` that lets you run what you have so far and see a result. Then replace it in the next
  section.
- The file is `generator/generate_raw_data.py`. Run every time with:
  ```bash
  cd ~/BRD_Supplier_Chain_Management_Medium
  .venv/bin/python -m generator.generate_raw_data
  ```
- If you type everything **exactly**, your final row counts will match the numbers at the end of
  this document exactly (same seed → same random sequence). If you change the **order** of
  `random.…` calls, the numbers change (the story still holds, it's forced by the rules).

Python rules to keep in mind while typing:
- Indentation (4 spaces) **is** the block structure. After every line ending in `:` (`def`, `for`,
  `if`, `else`, `with`, `while`) the next lines are indented one level more.
- Strings use `"..."` or `'...'` (same thing). `True`/`False`/`None` start with a capital letter.
- A line can continue inside `( )`, `[ ]`, `{ }` without any special character.

---

## Section 0a — docstring, imports, seed

```python
"""Generate the raw CSV files that imitate the source systems.

Plays the role of the outside world: ERP (suppliers, parts, purchase orders, shipments),
procurement (qualifications, Tier 2 network), supplier finance/quality (monthly metrics)
and a risk-intelligence feed (risk events).

Run from the project root:
    .venv/bin/python -m generator.generate_raw_data
"""
import csv
import random
from datetime import date, timedelta

from pipeline.common import RAW, AS_OF

random.seed(42)
```

| Line | Meaning |
|---|---|
| `"""…"""` | A **docstring**: a multi-line string at the top of a file = its documentation. Python ignores it when running; editors show it on hover. C#: `/// <summary>`. |
| `import csv` | The standard-library module for reading/writing CSV files. `import x` makes `x.something` available. C#: `using`. |
| `import random` | Random numbers. |
| `from datetime import date, timedelta` | Imports only two names from the module. `date` = a calendar day (no time); `timedelta` = a duration ("5 days"). Now you write `date(...)` instead of `datetime.date(...)`. |
| *(blank line)* | Convention: standard-library imports first, then a blank line, then your own modules. |
| `from pipeline.common import RAW, AS_OF` | Your own module from step 1: `RAW` = path to `data/raw`, `AS_OF` = `"2026-11-30"`. Works because you run with `-m` from the project root and `pipeline/` has `__init__.py`. |
| `random.seed(42)` | Fixes the starting point of the random-number sequence. Every run then produces the **same** "random" values → same data → stable demo. 42 is just a convention; any number works. |

---

## Section 0b — basic constants

```python
# =============================================================================
# 0. CONSTANTS
# =============================================================================
AS_OF_DATE = date.fromisoformat(AS_OF)
START_DATE = date(2025, 12, 1)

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

| Line | Meaning |
|---|---|
| `# ===…` | Comments (`#`). The banner just makes sections easy to find. |
| `AS_OF_DATE = date.fromisoformat(AS_OF)` | Converts the **text** `"2026-11-30"` into a real `date` object, so you can compare and add days. C#: `DateTime.Parse`. |
| `START_DATE = date(2025, 12, 1)` | First day of our 12-month history. `date(year, month, day)`. |
| **UPPER_CASE names** | Python has no `const`. By convention, names in capitals are constants — "don't change me". |
| `REGIONS = [ … ]` | A **list** (C#: `List<string>`): ordered, indexable from 0. |
| `COUNTRIES = { "key": [ … ], … }` | A **dict** (C#: `Dictionary<string, List<string>>`). `COUNTRIES["Europe"]` → the list of European countries. Used so a supplier's country always belongs to its region. |
| Trailing comma after the last item | Allowed and recommended: adding a line later doesn't touch the previous one. |
| `CATEGORIES` continuing on a 2nd line | Fine, because we're still inside `[ ]`. |

---

## Section 0c — word lists for names and parts

```python
NAME_PREFIX = ["Aero", "Titan", "Vector", "Meridian", "Apex", "Nimbus", "Orion", "Falcon",
               "Stratos", "Helix", "Quantum", "Zenith", "Corvid", "Polaris", "Vantage", "Kestrel"]
NAME_SUFFIX = ["Dynamics", "Precision", "Systems", "Components", "Aerospace", "Technologies",
               "Industries", "Manufacturing", "Avionics", "Structures"]

COMPONENTS = ["Machined brackets", "PCB assemblies", "Titanium forgings",
              "Wiring harness sub-assemblies", "Hydraulic seals", "Composite layups",
              "Fasteners", "Castings", "Sensors", "Bearings"]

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
    "Electrical & Wiring": ["Main Wiring Harness", "Generator Control Unit",
                            "Circuit Breaker Panel", "Battery Charger", "Power Distribution Unit",
                            "Connector Kit", "Bonding Strap Set", "Lighting Controller",
                            "Starter Generator", "Bus Bar"],
}
CRITICALITIES = ["AOG-Critical", "Critical", "Standard"]
COST_RANGE = {"AOG-Critical": (20_000, 400_000), "Critical": (2_000, 60_000), "Standard": (50, 5_000)}
```

| Line | Meaning |
|---|---|
| `NAME_PREFIX` / `NAME_SUFFIX` | Supplier names are built as prefix + suffix: 16 × 10 = 160 combinations — enough for 40 unique names. |
| `COMPONENTS` | What a Tier 2 delivers to a Tier 1 (a column of the network file). |
| `PART_NAMES` | A dict of lists: **10 part names per category**. Part 1 of Avionics is `PART_NAMES["Avionics"][0]`. |
| `CRITICALITIES` | The three clean criticality values. |
| `(20_000, 400_000)` | A **tuple**: a fixed pair of values, written with `( )`. Like a list, but can't be changed. C#: `(int, int)` value tuple. |
| `20_000` | Underscores in numbers are only for readability (= `20000`). C# allows the same. |
| `COST_RANGE` | Min/max unit cost per criticality: AOG-critical parts are expensive (engines, computers), standard parts cheap. |

---

## Section 0d — risk-event texts

```python
EVENT_TYPES = ["FINANCIAL", "QUALITY", "DELIVERY", "GEOPOLITICAL", "CAPACITY", "CYBER"]
EVENT_DESCRIPTIONS = {
    "FINANCIAL": ["Credit rating downgraded by agency", "Late payments to own sub-suppliers reported"],
    "QUALITY": ["Batch failed incoming inspection", "Customer escape: non-conforming part found in assembly"],
    "DELIVERY": ["Repeated missed ship dates on open orders", "Capacity constraint delaying deliveries"],
    "GEOPOLITICAL": ["New export restriction affecting raw material", "Regional instability near main plant"],
    "CAPACITY": ["Key production line down for maintenance", "Loss of skilled labour at main site"],
    "CYBER": ["Ransomware incident disrupted ERP", "Phishing breach reported by supplier"],
}
```
Two realistic sentences per event type; one is picked at random per event. Same dict-of-lists
pattern as `PART_NAMES`.

---

## Section 0e — the demo story

```python
# --- the demo story ----------------------------------------------------------
STORY_TRENDING = "SUP-007"          # MEDIUM today, projected HIGH in 30 days
HUB_TIER2 = "SUP-031"               # Tier 2 used by >= 7 Tier 1 suppliers
HUB2_TIER2 = "SUP-034"              # Tier 2 used by >= 4 Tier 1 suppliers
HIGH_RISK = {"SUP-003", "SUP-012", "SUP-019", "SUP-031"}
MEDIUM_RISK = {"SUP-005", "SUP-010", "SUP-015", "SUP-022", "SUP-028", "SUP-034", "SUP-037"}
STORY_PARTS = ["P-0001", "P-0002"]  # AOG-critical, single-sourced to SUP-007
```

| Line | Meaning |
|---|---|
| Named story constants | The demo depends on these ids. Naming them once means the rest of the code says `STORY_TRENDING`, not a mysterious `"SUP-007"` in ten places. |
| `# …` after code | An inline comment, explaining *why*. |
| `{"SUP-003", …}` | A **set** (C#: `HashSet<string>`): no order, no duplicates, very fast `in` checks. `{}` with plain values = set; `{}` with `key: value` pairs = dict. |
| `HIGH_RISK` / `MEDIUM_RISK` | Which suppliers behave badly. Everyone not listed (and not SUP-007) behaves well (LOW). |

---

## Section 0f — behaviour tables

```python
# (financial health, on-time rate, quality PPM) per profile — checked against the risk formula
PROFILE_BASELINE = {"LOW": (75, 0.95, 800), "MEDIUM": (45, 0.80, 3000), "HIGH": (20, 0.60, 5200)}
TRENDING_BASE = (62, 0.90, 2200)
TRENDING_METRICS = {
    "2026-06": (58, 0.85, 2500),
    "2026-07": (51, 0.80, 2900),
    "2026-08": (44, 0.76, 3300),
    "2026-09": (37, 0.71, 3800),
    "2026-10": (30, 0.67, 4200),
    "2026-11": (22, 0.62, 4600),
}
# (chance of being late, min days late, max days late) per profile
LATENESS = {"LOW": (0.10, 1, 5), "MEDIUM": (0.30, 3, 15), "HIGH": (0.60, 7, 40)}
```

| Line | Meaning |
|---|---|
| `PROFILE_BASELINE` | Typical monthly metrics per profile, as a 3-value tuple. With the risk formula these give ≈ 14 (LOW), 42 (MEDIUM), 75 (HIGH). |
| `TRENDING_BASE` | SUP-007's values for Dec 2025 – May 2026, while it's still healthy (≈ 28). |
| `TRENDING_METRICS` | SUP-007's exact values for the last 6 months: getting worse every month → score 35 → 66, projected 72. This is the "predictive" story. |
| `LATENESS` | For deliveries: e.g. HIGH → 60% of deliveries are late, by 7–40 days. |

---

## Section 0g — CSV column lists

```python
# CSV headers = column order of every output file
COLUMNS = {
    "suppliers": ["SUPPLIER_ID", "SUPPLIER_NAME", "TIER", "REGION", "COUNTRY", "CATEGORY",
                  "QUALIFICATION_STATUS", "ANNUAL_SPEND_USD"],
    "supplier_network": ["TIER1_SUPPLIER_ID", "TIER2_SUPPLIER_ID", "COMPONENT_SUPPLIED"],
    "parts": ["PART_NUMBER", "PART_NAME", "CATEGORY", "CRITICALITY", "UNIT_COST_USD"],
    "part_qualifications": ["PART_NUMBER", "SUPPLIER_ID", "IS_PRIMARY", "LEAD_TIME_DAYS",
                            "UNIT_COST_USD"],
    "purchase_orders": ["PO_NUMBER", "SUPPLIER_ID", "PART_NUMBER", "ORDER_DATE", "QUANTITY",
                        "UNIT_PRICE_USD", "STATUS"],
    "shipments": ["SHIPMENT_ID", "PO_NUMBER", "SHIP_DATE", "PROMISED_DATE", "DELIVERED_DATE",
                  "STATUS"],
    "supplier_monthly_metrics": ["SUPPLIER_ID", "MONTH", "FINANCIAL_HEALTH_SCORE", "ON_TIME_RATE",
                                 "QUALITY_PPM"],
    "risk_events": ["RISK_EVENT_ID", "SUPPLIER_ID", "EVENT_TYPE", "SEVERITY", "EVENT_DATE",
                    "DESCRIPTION"],
}
```
One dict: file name → list of column names (the CSV header, in this order). `write_csv` will look
up the header here, so every file's columns are defined in exactly one place.
UPPER_CASE column names on purpose: source systems often export like that — Silver renames them
to `snake_case` (step 03).

---

## Section 1a — `profile_of`

```python
# =============================================================================
# 1. HELPERS
# =============================================================================
def profile_of(supplier_id: str) -> str:
    """How a supplier behaves in the generated data: TRENDING, HIGH, MEDIUM or LOW."""
    if supplier_id == STORY_TRENDING:
        return "TRENDING"
    if supplier_id in HIGH_RISK:
        return "HIGH"
    if supplier_id in MEDIUM_RISK:
        return "MEDIUM"
    return "LOW"
```

| Line | Meaning |
|---|---|
| `def profile_of(supplier_id: str) -> str:` | Defines a function. `supplier_id: str` and `-> str` are **type hints**: documentation for you and the editor; Python doesn't enforce them. C#: `static string ProfileOf(string supplierId)`. |
| `"""…"""` (first line inside) | The function's docstring. |
| `if a == b:` | Comparison (`==`), then `:` and an indented block. No parentheses needed around the condition. |
| `return "TRENDING"` | Leaves the function immediately with this value. |
| `if supplier_id in HIGH_RISK:` | `in` checks membership in a set/list/dict. C#: `HIGH_RISK.Contains(id)`. |
| last `return "LOW"` | Reached only if no `if` returned earlier — the default. |

Why a function: every later section asks "how should this supplier behave?" — one answer, one place.

---

## Section 1b — `month_list` and `MONTHS`

```python
def month_list(end: date, n: int) -> list[str]:
    """The last n months ending at `end`, oldest first, as 'YYYY-MM'."""
    year, month = end.year, end.month
    months = []
    for _ in range(n):
        months.append(f"{year}-{month:02d}")
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    months.reverse()
    return months


MONTHS = month_list(AS_OF_DATE, 12)
```

| Line | Meaning |
|---|---|
| `-> list[str]` | Type hint: returns a list of strings. |
| `year, month = end.year, end.month` | **Multiple assignment** (tuple unpacking): two variables in one line. C#: `var (year, month) = (end.Year, end.Month);`. |
| `months = []` | Empty list. |
| `for _ in range(n):` | Repeat `n` times. `range(n)` = 0, 1, …, n-1. `_` is the conventional name for "a loop variable I don't use". |
| `f"{year}-{month:02d}"` | f-string. `{month:02d}` = integer, 2 digits, zero-padded → `"2026-06"`. C#: `$"{year}-{month:D2}"`. |
| `months.append(...)` | Add at the end. C#: `List.Add`. |
| `month -= 1` | Same as C#. (Python has **no** `month--`.) |
| `if month == 0: month = 12; year -= 1` | Going back from January wraps to December of the previous year. |
| `months.reverse()` | Reverses the list **in place** (we built it newest → oldest). |
| `MONTHS = month_list(AS_OF_DATE, 12)` | A module-level constant computed once: `["2025-12", …, "2026-11"]`. It's defined **after** the function because Python runs top to bottom — the function must exist first. |
| two blank lines | Python style (PEP 8): two blank lines between top-level functions. |

---

## Section 1c — date and number helpers

```python
def rand_date(start: date, end: date) -> date:
    """A random day between start and end (both included)."""
    return start + timedelta(days=random.randint(0, (end - start).days))


def random_day_in(month: str) -> date:
    """A random day (1-28) inside a 'YYYY-MM' month."""
    year, mon = month.split("-")
    return date(int(year), int(mon), random.randint(1, 28))


def noisy(value: float, spread: float, low: float, high: float) -> float:
    """value +/- a random amount up to `spread`, kept between low and high."""
    return max(low, min(high, value + random.uniform(-spread, spread)))
```

| Line | Meaning |
|---|---|
| `(end - start)` | Subtracting two dates gives a `timedelta`. `.days` = its length as an int. |
| `random.randint(0, n)` | Random int from 0 to n — **both included** (C#'s `Next` excludes the max; Python's `randint` doesn't). |
| `timedelta(days=...)` | `days=` is a **keyword argument**: you name the parameter when calling. C#: named arguments `days: 5`. |
| `start + timedelta(...)` | Date + duration = new date. C#: `start.AddDays(...)`. |
| `month.split("-")` | `"2026-06"` → `["2026", "06"]`. Unpacked into `year, mon`. |
| `int("06")` | Text → integer (6). C#: `int.Parse`. |
| `randint(1, 28)` | Days 1–28 exist in every month, so no invalid dates (no Feb 30). |
| `random.uniform(-s, s)` | Random float between -s and s. |
| `max(low, min(high, x))` | **Clamp**: keep x between low and high. C#: `Math.Clamp(x, low, high)`. |

---

## Section 1d — `write_csv`

```python
def write_csv(name: str, rows: list[dict]) -> None:
    """Write data/raw/<name>.csv with the header from COLUMNS."""
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{name}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS[name])
        writer.writeheader()
        writer.writerows(rows)
    print(f"raw/{name}.csv: {len(rows)} rows")
```

| Line | Meaning |
|---|---|
| `-> None` | Returns nothing. C#: `void`. |
| `RAW.mkdir(parents=True, exist_ok=True)` | Creates the `data/raw` folder (and missing parents); no error if it already exists. Same as `mkdir -p`. |
| `RAW / f"{name}.csv"` | `pathlib` joins paths with `/`. C#: `Path.Combine(raw, $"{name}.csv")`. |
| `with open(path, "w", …) as f:` | Opens the file for **w**riting (overwrites). `with` closes it automatically at the end of the block, even on error. C#: `using var f = …`. |
| `newline=""` | Required by the `csv` module; otherwise you may get empty lines between rows. |
| `encoding="utf-8"` | Explicit text encoding — always set it. |
| `csv.DictWriter(f, fieldnames=…)` | A writer that takes **dicts** and writes their values in the order of `fieldnames`. |
| `writer.writeheader()` | Writes the first line: the column names. |
| `writer.writerows(rows)` | Writes every dict as a line. A value of `None` becomes an **empty cell** — that's how missing values are produced. |
| `print(f"…{len(rows)}…")` | `len(x)` = number of elements. C#: `.Count`. |

> **Run it now** — temporary `main()` at the bottom of the file:
> ```python
> def main() -> None:
>     print(MONTHS)
>     print(profile_of("SUP-007"), profile_of("SUP-003"), profile_of("SUP-001"))
>     print(rand_date(START_DATE, AS_OF_DATE), random_day_in("2026-02"))
>
>
> if __name__ == "__main__":
>     main()
> ```
> Expect 12 months from `2025-12` to `2026-11`, then `TRENDING HIGH LOW`, then two dates.
> `if __name__ == "__main__":` — true only when the file is **run**, not when imported. C#: `Main`.

---

## Section 2 — suppliers

```python
# =============================================================================
# 2. SUPPLIERS
# =============================================================================
def unique_name(used: set) -> str:
    """A company name that hasn't been used yet."""
    while True:
        name = f"{random.choice(NAME_PREFIX)} {random.choice(NAME_SUFFIX)}"
        if name not in used:
            used.add(name)
            return name


def build_suppliers() -> list[dict]:
    rows = []
    used_names = set()
    for i in range(1, 41):
        supplier_id = f"SUP-{i:03d}"
        tier = 1 if i <= 25 else 2
        region = random.choice(REGIONS)
        status = "PROBATION" if profile_of(supplier_id) == "HIGH" else "QUALIFIED"
        rows.append({
            "SUPPLIER_ID": supplier_id,
            "SUPPLIER_NAME": unique_name(used_names),
            "TIER": tier,
            "REGION": region,
            "COUNTRY": random.choice(COUNTRIES[region]),
            "CATEGORY": CATEGORIES[(i - 1) % len(CATEGORIES)],
            "QUALIFICATION_STATUS": status,
            "ANNUAL_SPEND_USD": round(random.uniform(500_000, 40_000_000), 2) if tier == 1 else None,
        })
    rows[23]["QUALIFICATION_STATUS"] = "CONDITIONAL"     # SUP-024 (index 23)
    rows[39]["QUALIFICATION_STATUS"] = "DISQUALIFIED"    # SUP-040 (index 39)
    return rows
```

| Line | Meaning |
|---|---|
| `while True:` | Loop forever — until a `return` (or `break`) leaves it. C#: `while (true)`. |
| `random.choice(list)` | One random element. |
| `if name not in used:` | `not in` = the opposite of `in`. |
| `used.add(name)` | Add to the set (sets use `add`, lists use `append`). |
| `used_names = set()` | An **empty set**. (`{}` would be an empty *dict*, not a set!) |
| `for i in range(1, 41):` | i = 1 … 40. The end of `range` is **excluded**. |
| `f"SUP-{i:03d}"` | 3 digits → `SUP-007`. |
| `1 if i <= 25 else 2` | Python's ternary: *value_if_true* `if` *condition* `else` *value_if_false*. C#: `i <= 25 ? 1 : 2`. |
| `rows.append({ … })` | Appends one dict = one CSV row. Keys must be the column names from `COLUMNS`. |
| `"SUPPLIER_NAME": unique_name(used_names)` | The function **modifies** `used_names` (sets are passed by reference, like C# reference types). |
| `random.choice(COUNTRIES[region])` | A country from the chosen region's list — they always match. |
| `(i - 1) % len(CATEGORIES)` | `%` = remainder. 0,1,2,3,4,5,0,1,… → categories rotate evenly. SUP-007 → index 0 → `Avionics`. |
| `round(x, 2)` | 2 decimals (money). |
| `… if tier == 1 else None` | Tier 2 suppliers get no spend → empty cell. |
| `rows[23][…] = …` | Lists are 0-based: index 23 = the 24th row = SUP-024. One CONDITIONAL and one DISQUALIFIED supplier for variety. |

> **Run it now** — replace `main()`:
> ```python
> def main() -> None:
>     suppliers = build_suppliers()
>     write_csv("suppliers", suppliers)
> ```
> Then `head -8 data/raw/suppliers.csv`. SUP-007 must be Tier 1, Avionics.

---

## Section 3 — the Tier 1 → Tier 2 network

```python
# =============================================================================
# 3. TIER 1 -> TIER 2 NETWORK
# =============================================================================
def build_network(suppliers: list[dict]) -> list[dict]:
    tier1 = [s["SUPPLIER_ID"] for s in suppliers if s["TIER"] == 1]
    tier2 = [s["SUPPLIER_ID"] for s in suppliers if s["TIER"] == 2]
    links = set()

    # the story: SUP-031 is shared by 7 Tier 1 suppliers (always including SUP-007)
    hub_users = random.sample(tier1, 7)
    if STORY_TRENDING not in hub_users:
        hub_users[0] = STORY_TRENDING
    for t1 in hub_users:
        links.add((t1, HUB_TIER2))

    # and SUP-034 by 4 other Tier 1 suppliers
    others = [t for t in tier1 if t not in hub_users]
    for t1 in random.sample(others, 4):
        links.add((t1, HUB2_TIER2))

    # every Tier 1 ends with 1 to 3 Tier 2 suppliers
    for t1 in tier1:
        target = random.randint(1, 3)
        while sum(1 for a, _ in links if a == t1) < target:
            links.add((t1, random.choice(tier2)))

    return [
        {"TIER1_SUPPLIER_ID": t1, "TIER2_SUPPLIER_ID": t2, "COMPONENT_SUPPLIED": random.choice(COMPONENTS)}
        for t1, t2 in sorted(links)
    ]
```

| Line | Meaning |
|---|---|
| `[s["SUPPLIER_ID"] for s in suppliers if s["TIER"] == 1]` | **List comprehension**: build a list in one expression. Read it as "the `SUPPLIER_ID` of each `s` in `suppliers` where tier is 1". C#: `suppliers.Where(s => s.Tier == 1).Select(s => s.Id).ToList()`. |
| `links = set()` | A set of `(tier1, tier2)` **tuples** → a pair can't be added twice. C#: `HashSet<(string, string)>`. |
| `random.sample(tier1, 7)` | 7 **different** random elements. |
| `hub_users[0] = STORY_TRENDING` | Replace the first one if SUP-007 wasn't picked — the story needs SUP-007 to depend on the hub. |
| `links.add((t1, HUB_TIER2))` | Note the double parentheses: the inner pair is the tuple being added. |
| `[t for t in tier1 if t not in hub_users]` | Tier 1s that are not hub users, so SUP-034's users are different suppliers. |
| `sum(1 for a, _ in links if a == t1)` | Counts the links that start at `t1`: a **generator expression** inside `sum`. `a, _` unpacks each tuple; `_` = "ignore the 2nd value". C#: `links.Count(l => l.Item1 == t1)`. |
| `while … < target:` | Keep adding random Tier 2s until this Tier 1 has `target` links. Adding a duplicate does nothing (it's a set), so the loop just tries again. |
| `return [ {…} for t1, t2 in sorted(links) ]` | Turn each tuple into a row dict. |
| `sorted(links)` | **Important**: a set has no reliable order between runs. Sorting first makes the output — and the `random.choice` calls inside — identical every run. |

> **Run it now**: in `main()` add `write_csv("supplier_network", build_network(suppliers))`.
> `grep -c SUP-031 data/raw/supplier_network.csv` → at least 7.

---

## Section 4 — parts

```python
# =============================================================================
# 4. PARTS
# =============================================================================
def build_parts() -> list[dict]:
    rows = []
    for i in range(1, 61):
        part_id = f"P-{i:04d}"
        category = CATEGORIES[(i - 1) // 10]
        criticality = random.choices(CRITICALITIES, weights=[25, 35, 40], k=1)[0]
        if part_id in STORY_PARTS:
            criticality = "AOG-Critical"
        low, high = COST_RANGE[criticality]
        rows.append({
            "PART_NUMBER": part_id,
            "PART_NAME": PART_NAMES[category][(i - 1) % 10],
            "CATEGORY": category,
            "CRITICALITY": criticality,
            "UNIT_COST_USD": round(random.uniform(low, high), 2),
        })
    return rows
```

| Line | Meaning |
|---|---|
| `f"P-{i:04d}"` | 4 digits → `P-0001`. |
| `(i - 1) // 10` | `//` = **integer division** (drops decimals). Parts 1–10 → 0 (Avionics), 11–20 → 1, … → 10 parts per category. C#: `/` between ints. |
| `random.choices(list, weights=[…], k=1)[0]` | **Weighted** pick: 25% AOG-Critical, 35% Critical, 40% Standard. `choices` returns a list (`k` items), so `[0]` takes the single item. (Don't confuse with `choice`, singular.) |
| `if part_id in STORY_PARTS:` | Story override: P-0001 and P-0002 are always AOG-critical. |
| `low, high = COST_RANGE[criticality]` | Unpacks the tuple `(20000, 400000)` into two variables. |
| `PART_NAMES[category][(i - 1) % 10]` | Category's list, then position 0–9 inside it. |

> **Run it now**: `write_csv("parts", build_parts())` in `main()`.

---

## Section 5a — qualification rows for one part

```python
# =============================================================================
# 5. PART QUALIFICATIONS (which supplier may make which part)
# =============================================================================
def qualification_rows(part: dict, supplier_ids: list[str]) -> list[dict]:
    """One row per supplier; the first one is the primary."""
    rows = []
    primary_lead = random.randint(20, 120)
    primary_cost = round(part["UNIT_COST_USD"] * random.uniform(0.95, 1.05), 2)
    for index, supplier_id in enumerate(supplier_ids):
        if index == 0:
            lead, cost, is_primary = primary_lead, primary_cost, "Y"
        else:
            lead = min(180, round(primary_lead * random.uniform(1.1, 1.6)))
            cost = round(primary_cost * random.uniform(1.05, 1.25), 2)
            is_primary = "N"
        rows.append({
            "PART_NUMBER": part["PART_NUMBER"],
            "SUPPLIER_ID": supplier_id,
            "IS_PRIMARY": is_primary,
            "LEAD_TIME_DAYS": lead,
            "UNIT_COST_USD": cost,
        })
    return rows
```

| Line | Meaning |
|---|---|
| `primary_lead`, `primary_cost` | The primary supplier's lead time (20–120 days) and price (part cost ± 5%). |
| `for index, supplier_id in enumerate(supplier_ids):` | `enumerate` gives position **and** value. C#: `foreach` + a counter, or `Select((id, i) => …)`. |
| `if index == 0:` | The first supplier in the list is the primary. |
| `lead, cost, is_primary = a, b, "Y"` | Three assignments in one line (tuple unpacking). |
| `min(180, round(…))` | Alternates are 10–60% slower, but never more than 180 days. `round(x)` without digits → integer. |
| `primary_cost * uniform(1.05, 1.25)` | Alternates are 5–25% more expensive — realistic, and it makes the cost comparison on page 4 interesting. |

## Section 5b — `build_qualifications`

```python
def build_qualifications(parts: list[dict], suppliers: list[dict]) -> list[dict]:
    tier1_by_category = {
        category: [s["SUPPLIER_ID"] for s in suppliers if s["TIER"] == 1 and s["CATEGORY"] == category]
        for category in CATEGORIES
    }

    # 1. random qualifications per part (story parts forced to SUP-007 only)
    by_part = {}
    for part in parts:
        if part["PART_NUMBER"] in STORY_PARTS:
            chosen = [STORY_TRENDING]
        else:
            candidates = tier1_by_category[part["CATEGORY"]]
            n = random.choices([1, 2, 3], weights=[40, 40, 20], k=1)[0]
            chosen = random.sample(candidates, min(n, len(candidates)))
        by_part[part["PART_NUMBER"]] = qualification_rows(part, chosen)
```

| Line | Meaning |
|---|---|
| `{ category: [ … ] for category in CATEGORIES }` | **Dict comprehension**: key = category, value = list of Tier 1 ids in that category. C#: `CATEGORIES.ToDictionary(c => c, c => suppliers.Where(…).Select(…).ToList())`. |
| `and` | Logical AND (C#: `&&`). Python uses words: `and`, `or`, `not`. |
| `by_part = {}` | Empty dict: part id → its list of qualification rows. Grouping by part makes the next two fixes easy. |
| `chosen = [STORY_TRENDING]` | P-0001 / P-0002: only SUP-007 → single-source by design. |
| `n = random.choices([1, 2, 3], weights=[40, 40, 20], k=1)[0]` | 40% single-source, 40% two suppliers, 20% three. |
| `min(n, len(candidates))` | Never ask for more suppliers than exist in the category (`sample` would crash). |

```python
    # 2. at least 4 AOG-critical parts must be single-sourced
    aog_ids = [p["PART_NUMBER"] for p in parts if p["CRITICALITY"] == "AOG-Critical"]
    single_aog = [pid for pid in aog_ids if len(by_part[pid]) == 1]
    for pid in aog_ids:
        if len(single_aog) >= 4:
            break
        if len(by_part[pid]) > 1:
            by_part[pid] = by_part[pid][:1]          # keep only the primary
            single_aog.append(pid)
```

| Line | Meaning |
|---|---|
| `single_aog` | AOG-critical parts that already have exactly one supplier. |
| `break` | Leaves the `for` loop immediately (we have enough). |
| `by_part[pid][:1]` | **Slicing**: `list[start:end]` → elements from `start` up to `end` (excluded). `[:1]` = only the first element = the primary. C#: `.Take(1).ToList()`. |
| why | Guarantees the dashboard has ≥ 4 "AOG-critical, single-source" parts to show, whatever the random draw. |

```python
    # 3. every Tier 1 supplier must be qualified for at least one part
    used = {row["SUPPLIER_ID"] for rows in by_part.values() for row in rows}
    for supplier in suppliers:
        sid = supplier["SUPPLIER_ID"]
        if supplier["TIER"] != 1 or sid in used:
            continue
        options = [p for p in parts
                   if p["CATEGORY"] == supplier["CATEGORY"] and p["PART_NUMBER"] not in STORY_PARTS]
        options.sort(key=lambda p: len(by_part[p["PART_NUMBER"]]), reverse=True)   # multi-source first
        part = options[0]
        primary = by_part[part["PART_NUMBER"]][0]
        by_part[part["PART_NUMBER"]].append({
            "PART_NUMBER": part["PART_NUMBER"],
            "SUPPLIER_ID": sid,
            "IS_PRIMARY": "N",
            "LEAD_TIME_DAYS": min(180, round(primary["LEAD_TIME_DAYS"] * random.uniform(1.1, 1.6))),
            "UNIT_COST_USD": round(primary["UNIT_COST_USD"] * random.uniform(1.05, 1.25), 2),
        })
        used.add(sid)

    return [row for rows in by_part.values() for row in rows]
```

| Line | Meaning |
|---|---|
| `{row["SUPPLIER_ID"] for rows in … for row in rows}` | A **set comprehension** with **two** `for`s — nested loops, read left to right: for each list of rows, for each row in it. Result: every supplier id that has at least one qualification. C#: `byPart.Values.SelectMany(r => r).Select(r => r.SupplierId).ToHashSet()`. |
| `by_part.values()` | All the values of a dict (C#: `.Values`). |
| `!=`, `or` | Not equal; logical OR (C#: `||`). |
| `continue` | Skip to the next loop iteration (C# same). Tier 2s and already-used suppliers are skipped. |
| `options.sort(key=lambda p: …, reverse=True)` | Sorts **in place** by a computed key. `lambda p: …` = a small anonymous function (C#: `p => …`). Here: parts with the most suppliers first, so adding an alternate there doesn't turn a single-source part into a multi-source one. |
| `options[0]` | The best candidate part. |
| `by_part[...][0]` | That part's primary row — the alternate's lead time and cost are based on it. |
| last `return` | Flattens the dict of lists back into one list (same double-`for` pattern). C#: `SelectMany`. |
| why | A Tier 1 with no part would make the disruption simulator show "0 parts affected" for it. |

> **Run it now**: in `main()`:
> ```python
>     parts = build_parts()
>     write_csv("parts", parts)
>     write_csv("part_qualifications", build_qualifications(parts, suppliers))
> ```
> `grep P-0001 data/raw/part_qualifications.csv` → exactly one line, with SUP-007.

---

## Section 6 — purchase orders and shipments

```python
# =============================================================================
# 6. PURCHASE ORDERS + SHIPMENTS
# =============================================================================
def lateness(supplier_id: str, order_date: date) -> int:
    """Days late for one delivery (0 = on time), based on the supplier's profile."""
    profile = profile_of(supplier_id)
    if profile == "TRENDING":
        chance = 0.10 if order_date < date(2026, 6, 1) else 0.50
        low, high = 5, 25
    else:
        chance, low, high = LATENESS[profile]
    if random.random() < chance:
        return random.randint(low, high)
    return 0
```

| Line | Meaning |
|---|---|
| `order_date < date(2026, 6, 1)` | Dates compare directly with `<`. SUP-007 becomes unreliable from June 2026 — consistent with its metrics. |
| `chance, low, high = LATENESS[profile]` | Unpack the 3-value tuple. |
| `random.random() < chance` | `random()` is a float in [0, 1). "Less than 0.30" happens 30% of the time — the standard way to simulate a probability. |

```python
def build_purchase_orders_and_shipments(qualifications: list[dict]) -> tuple[list[dict], list[dict]]:
    pos = []
    shipments = []
    for i in range(1, 401):
        q = random.choice(qualifications)
        cost = q["UNIT_COST_USD"]
        order_date = rand_date(START_DATE, AS_OF_DATE)
        if cost > 50_000:
            quantity = random.randint(1, 4)
        elif cost > 2_000:
            quantity = random.randint(5, 40)
        else:
            quantity = random.randint(20, 500)
```

| Line | Meaning |
|---|---|
| `-> tuple[list[dict], list[dict]]` | Returns **two** lists at once. |
| `q = random.choice(qualifications)` | Each PO is for an existing (supplier, part) qualification — you can't order a part from a supplier that isn't qualified for it. |
| `if / elif / else` | `elif` = C#'s `else if`. Expensive parts are ordered in small quantities. |

```python
        promised = order_date + timedelta(days=q["LEAD_TIME_DAYS"])
        ship = promised - timedelta(days=random.randint(3, 10))
        delivered = promised + timedelta(days=lateness(q["SUPPLIER_ID"], order_date))

        if random.random() < 0.03:
            status = "CANCELLED"
        elif delivered <= AS_OF_DATE:
            status = "RECEIVED"
        elif ship <= AS_OF_DATE:
            status = "SHIPPED"
        else:
            status = "OPEN"
```

| Line | Meaning |
|---|---|
| `promised` | The promised delivery date = order date + the supplier's lead time for this part. |
| `ship` | Shipped 3–10 days before the promised date (transit time). |
| `delivered` | Promised date + lateness (0 when on time). |
| status block | The status **follows from the dates** compared with `AS_OF` ("today"): already delivered → RECEIVED; on the way → SHIPPED; not shipped yet → OPEN; plus 3% cancelled. That's how real ERP data behaves, and it keeps everything consistent with the as-of date. |

```python
        po_id = f"PO-{i:05d}"
        pos.append({
            "PO_NUMBER": po_id,
            "SUPPLIER_ID": q["SUPPLIER_ID"],
            "PART_NUMBER": q["PART_NUMBER"],
            "ORDER_DATE": order_date.isoformat(),
            "QUANTITY": quantity,
            "UNIT_PRICE_USD": round(cost * random.uniform(0.97, 1.05), 2),
            "STATUS": status,
        })

        if status in ("RECEIVED", "SHIPPED"):
            shipments.append({
                "SHIPMENT_ID": f"SH-{len(shipments) + 1:05d}",
                "PO_NUMBER": po_id,
                "SHIP_DATE": ship.isoformat(),
                "PROMISED_DATE": promised.isoformat(),
                "DELIVERED_DATE": delivered.isoformat() if status == "RECEIVED" else None,
                "STATUS": "DELIVERED" if status == "RECEIVED" else "IN_TRANSIT",
            })
    return pos, shipments
```

| Line | Meaning |
|---|---|
| `order_date.isoformat()` | date → `"2026-03-14"` text for the CSV. |
| `cost * uniform(0.97, 1.05)` | The actual price varies a little from the qualified price. |
| `status in ("RECEIVED", "SHIPPED")` | Membership in a tuple. Only shipped orders get a shipment row. |
| `len(shipments) + 1` | Shipment ids are numbered in creation order: SH-00001, SH-00002 … |
| `… if status == "RECEIVED" else None` | In-transit shipments have no delivery date yet → empty cell. |
| `return pos, shipments` | Returns a tuple of two lists; the caller unpacks it: `pos, shipments = build_…(…)`. |

> **Run it now**: in `main()`:
> ```python
>     quals = build_qualifications(parts, suppliers)
>     write_csv("part_qualifications", quals)
>     pos, shipments = build_purchase_orders_and_shipments(quals)
>     write_csv("purchase_orders", pos)
>     write_csv("shipments", shipments)
> ```

---

## Section 7 — monthly metrics

```python
# =============================================================================
# 7. MONTHLY METRICS (input of the risk model)
# =============================================================================
def build_monthly_metrics(suppliers: list[dict]) -> list[dict]:
    rows = []
    for supplier in suppliers:
        supplier_id = supplier["SUPPLIER_ID"]
        profile = profile_of(supplier_id)
        for month in MONTHS:
            if profile == "TRENDING":
                health, on_time, ppm = TRENDING_METRICS.get(month, TRENDING_BASE)
            else:
                base_health, base_on_time, base_ppm = PROFILE_BASELINE[profile]
                health = round(noisy(base_health, 2, 0, 100), 1)
                on_time = round(noisy(base_on_time, 0.01, 0, 1), 3)
                ppm = round(noisy(base_ppm, 150, 0, 9000))
            rows.append({
                "SUPPLIER_ID": supplier_id,
                "MONTH": month,
                "FINANCIAL_HEALTH_SCORE": health,
                "ON_TIME_RATE": on_time,
                "QUALITY_PPM": ppm,
            })
    return rows
```

| Line | Meaning |
|---|---|
| two nested `for`s | 40 suppliers × 12 months = 480 rows. |
| `TRENDING_METRICS.get(month, TRENDING_BASE)` | `dict.get(key, default)`: the value if the key exists, otherwise the default. Months before June aren't in the dict → the healthy base values. C#: `dict.GetValueOrDefault(key, fallback)`. |
| `health, on_time, ppm = …` | Unpack the 3-tuple. |
| `noisy(base, 2, 0, 100)` | ± 2 points of random noise, kept within 0–100 — real metrics are never perfectly flat. SUP-007 gets **no** noise, so its story is exact. |
| `round(x, 1)`, `round(x, 3)`, `round(x)` | Realistic precision: health 1 decimal, on-time 3 decimals, PPM whole number. |

> **Run it now**: `write_csv("supplier_monthly_metrics", build_monthly_metrics(suppliers))`.
> `grep "SUP-007,2026-11" data/raw/supplier_monthly_metrics.csv` → `SUP-007,2026-11,22,0.62,4600`.

---

## Section 8 — risk events

```python
# =============================================================================
# 8. RISK EVENTS (risk-intelligence feed)
# =============================================================================
def severities_for(profile: str, month: str) -> list[str]:
    """Which events a supplier gets in one month (see the targets in the guide)."""
    if profile == "LOW":
        return ["LOW"] if random.random() < 0.10 else []
    if profile == "MEDIUM":
        return ["MEDIUM", "LOW"] if random.random() < 0.5 else ["MEDIUM"]
    if profile == "HIGH":
        return ["CRITICAL", "MEDIUM"]
    # TRENDING (SUP-007)
    if month < "2026-06":
        return ["MEDIUM"]
    if month in ("2026-06", "2026-07"):
        return ["HIGH"]
    if month in ("2026-08", "2026-09"):
        return ["HIGH", "LOW"]
    return ["HIGH", "MEDIUM"]
```

| Line | Meaning |
|---|---|
| returns a list | 0, 1 or 2 severities for that supplier in that month. With weights LOW 1, MEDIUM 2, HIGH 4, CRITICAL 8, these hit the targets in step 02 (e.g. HIGH profile = 8 + 2 = 10 per month). |
| `month < "2026-06"` | Comparing **strings**: `"YYYY-MM"` text sorts in date order, so string comparison works here. |
| SUP-007 branches | Its events get worse from June (4 → 5 → 6 per month), matching its falling metrics. |

```python
def build_risk_events(suppliers: list[dict]) -> list[dict]:
    events = []
    for supplier in suppliers:
        supplier_id = supplier["SUPPLIER_ID"]
        profile = profile_of(supplier_id)
        for month in MONTHS:
            for severity in severities_for(profile, month):
                if profile == "TRENDING":
                    event_type = random.choice(["FINANCIAL", "DELIVERY"])
                else:
                    event_type = random.choice(EVENT_TYPES)
                events.append({
                    "SUPPLIER_ID": supplier_id,
                    "EVENT_TYPE": event_type,
                    "SEVERITY": severity,
                    "EVENT_DATE": random_day_in(month).isoformat(),
                    "DESCRIPTION": random.choice(EVENT_DESCRIPTIONS[event_type]),
                })
    events.sort(key=lambda e: (e["EVENT_DATE"], e["SUPPLIER_ID"]))
    for number, event in enumerate(events, start=1):
        event["RISK_EVENT_ID"] = f"RE-{number:04d}"
    return events
```

| Line | Meaning |
|---|---|
| three nested `for`s | supplier → month → each event of that month. |
| SUP-007 types | Only FINANCIAL and DELIVERY — they match its falling health and on-time rate (a nice detail to point at in the demo). |
| `EVENT_DESCRIPTIONS[event_type]` | The description list for that type; one sentence picked. |
| `events.sort(key=lambda e: (date, supplier))` | Sort by date, then supplier id (sorting by a **tuple** = by the first value, ties broken by the second). |
| `enumerate(events, start=1)` | Count from 1 instead of 0. |
| `event["RISK_EVENT_ID"] = …` | Adds a new key to an existing dict. Ids are given **after** sorting, so RE-0001 is the oldest event. The dict didn't have this key before — that's fine; `DictWriter` writes columns in `COLUMNS` order regardless. |

> **Run it now**: `write_csv("risk_events", build_risk_events(suppliers))`.

---

## Section 9 — make it messy

```python
# =============================================================================
# 9. MAKE IT MESSY (data-quality problems Silver must fix)
# =============================================================================
SEVERITY_VARIANTS = {
    "LOW": ["Sev-1", "low"],
    "MEDIUM": ["Sev-2", "Med"],
    "HIGH": ["Sev-3", "high", "H"],
    "CRITICAL": ["Sev-4", "crit"],
}


def inject_mess(clean: dict) -> dict:
    """Return dirty COPIES of every table and print what was injected."""
    data = {name: [dict(row) for row in rows] for name, rows in clean.items()}
```

| Line | Meaning |
|---|---|
| `SEVERITY_VARIANTS` | Other ways real feeds write the same severity. Each variant keeps the **meaning** (Silver maps `Sev-3` back to `HIGH`). |
| `clean.items()` | All (key, value) pairs of a dict. C#: iterating a `Dictionary` gives `KeyValuePair`s. |
| `[dict(row) for row in rows]` | `dict(row)` makes a **copy** of each row. ⚠️ Without it, changing `data` would also change `clean` — both would point to the same dict objects (like two C# variables referencing the same object). |
| why copies | The clean data stays clean in memory; only the copies written to disk are dirty. |

```python
    # --- suppliers ---
    suppliers = data["suppliers"]
    duplicates = random.sample(suppliers, 2)
    duplicate_ids = {row["SUPPLIER_ID"] for row in duplicates}
    suppliers.extend(dict(row) for row in duplicates)
    print("MESS suppliers: duplicate rows for", sorted(duplicate_ids))

    pool = [row for row in suppliers[:40] if row["SUPPLIER_ID"] not in duplicate_ids]
    for row in random.sample(pool, 3):
        row["SUPPLIER_NAME"] = f"  {row['SUPPLIER_NAME']} "
        print("MESS suppliers: spaces around name of", row["SUPPLIER_ID"])
    for region, bad_value in [("North America", "north america"),
                              ("Middle East & Africa", "EMEA"),
                              ("Asia-Pacific", "APAC")]:
        row = next((r for r in pool if r["REGION"] == region), None)
        if row is not None:
            row["REGION"] = bad_value
            print(f"MESS suppliers: region '{bad_value}' on", row["SUPPLIER_ID"])
```

| Line | Meaning |
|---|---|
| `suppliers.extend(…)` | Appends **several** items (C#: `AddRange`). Two exact duplicate rows. |
| `print("text", value)` | `print` with several arguments separates them with spaces. |
| `suppliers[:40]` | The first 40 rows (the originals, not the appended duplicates). |
| `pool` | Rows we may damage further — the duplicated suppliers are left alone so their two copies stay **identical** (Silver's de-duplication must find them). |
| `f"  {row['SUPPLIER_NAME']} "` | Inside an f-string with `"…"`, use `'…'` for the dict key (different quote type). |
| `for region, bad_value in [ (…), (…) ]:` | Loop over a list of pairs, unpacking each. |
| `next((r for r in pool if …), None)` | The **first** element matching the condition, or `None` if none. C#: `pool.FirstOrDefault(r => r.Region == region)`. |
| `if row is not None:` | Check for "nothing found". Use `is` / `is not` with `None` (C#: `!= null`). |

```python
    # --- parts ---
    parts = data["parts"]
    variants = {"AOG-Critical": ["AOG Critical", "aog-critical"], "Critical": ["CRITICAL"], "Standard": ["std"]}
    for clean_value, bad_values in variants.items():
        rows = [r for r in parts if r["CRITICALITY"] == clean_value]
        for row, bad_value in zip(random.sample(rows, len(bad_values)), bad_values):
            row["CRITICALITY"] = bad_value
            print(f"MESS parts: criticality '{bad_value}' on", row["PART_NUMBER"])
    row = random.choice([r for r in parts if r["CRITICALITY"] == "Standard"])
    row["UNIT_COST_USD"] = "TBD"
    print("MESS parts: unit cost 'TBD' on", row["PART_NUMBER"])
```

| Line | Meaning |
|---|---|
| `variants` | Bad spellings **per correct value**, so e.g. `std` only replaces a Standard part — the meaning survives cleaning. |
| `zip(a, b)` | Walks two lists side by side, giving pairs (C#: `a.Zip(b)`). Each sampled row gets one bad spelling. |
| `"TBD"` | Text in a number column — Silver's `try_cast` will turn it into NULL (like `n/a` in the course). |

```python
    # --- part qualifications ---
    quals = data["part_qualifications"]
    for row in random.sample(quals, 12):
        row["IS_PRIMARY"] = random.choice(["yes", "1"]) if row["IS_PRIMARY"] == "Y" else random.choice(["n", "no", "0"])
    print("MESS part_qualifications: IS_PRIMARY as yes/1/n/no/0 in 12 rows")
    quals.append(dict(quals[0], SUPPLIER_ID="SUP-999", IS_PRIMARY="N"))
    print("MESS part_qualifications: row for unknown supplier SUP-999")
```

| Line | Meaning |
|---|---|
| `yes`/`1` vs `n`/`no`/`0` | Different systems write booleans differently; the meaning (primary or not) is kept. |
| `dict(quals[0], SUPPLIER_ID="SUP-999", …)` | A copy of the first row **with some keys overridden**. C#: `row with { SupplierId = "SUP-999" }` on a record. |
| SUP-999 | A supplier that doesn't exist → Silver's join check must send it to quarantine. |

```python
    # --- purchase orders ---
    pos = data["purchase_orders"]
    for row in pos:
        if random.random() < 0.10:
            row["ORDER_DATE"] = date.fromisoformat(row["ORDER_DATE"]).strftime("%m/%d/%Y")
        if random.random() < 0.10:
            row["UNIT_PRICE_USD"] = f"${row['UNIT_PRICE_USD']:,.2f}"
    print("MESS purchase_orders: ~10% dates as MM/DD/YYYY, ~10% prices as '$1,234.56'")
    for row, bad_quantity in zip(random.sample(pos, 3), [0, -5, -1]):
        row["QUANTITY"] = bad_quantity
        print(f"MESS purchase_orders: quantity {bad_quantity} on", row["PO_NUMBER"])
```

| Line | Meaning |
|---|---|
| `.strftime("%m/%d/%Y")` | date → text in a custom format: `03/14/2026` (US style). `%m` month, `%d` day, `%Y` 4-digit year. C#: `ToString("MM/dd/yyyy")`. |
| `f"${x:,.2f}"` | The first `$` is a literal dollar sign. `:,.2f` = thousands separator + 2 decimals → `$62,732.73`. |
| quantities 0 / −5 / −1 | Impossible values → Silver's business rule rejects them. |

```python
    # --- shipments ---
    shipments = data["shipments"]
    delivered = [r for r in shipments if r["DELIVERED_DATE"]]
    for row in random.sample(delivered, 2):
        ship = date.fromisoformat(row["SHIP_DATE"])
        row["DELIVERED_DATE"] = (ship - timedelta(days=random.randint(2, 6))).isoformat()
        print("MESS shipments: delivered before shipped on", row["SHIPMENT_ID"])
    mixed_case = {"DELIVERED": "Delivered", "IN_TRANSIT": "in transit"}
    for row in shipments:
        if random.random() < 0.20:
            row["STATUS"] = mixed_case[row["STATUS"]]
    print("MESS shipments: ~20% status in mixed case")
```

| Line | Meaning |
|---|---|
| `if r["DELIVERED_DATE"]` | **Truthiness**: `None` and `""` count as false, non-empty text as true. So this keeps only shipments that have a delivery date. C#: `!string.IsNullOrEmpty(x)`. |
| delivered before shipped | An impossible timeline → Silver rejects it. |
| `mixed_case[...]` | Lookup: `DELIVERED` → `Delivered`. Same meaning, different spelling. |

```python
    # --- monthly metrics (never SUP-007: the story must survive) ---
    others = [r for r in data["supplier_monthly_metrics"] if r["SUPPLIER_ID"] != STORY_TRENDING]
    for row in others:
        if random.random() < 0.05:
            row["ON_TIME_RATE"] = round(row["ON_TIME_RATE"] * 100, 1)
    print("MESS supplier_monthly_metrics: ~5% on-time rates as percent")
    for row in random.sample(others, 6):
        column = random.choice(["FINANCIAL_HEALTH_SCORE", "ON_TIME_RATE", "QUALITY_PPM"])
        row[column] = None
        print(f"MESS supplier_monthly_metrics: empty {column} for", row["SUPPLIER_ID"], row["MONTH"])
```

| Line | Meaning |
|---|---|
| `others` | A list of the **same dict objects** as in `data` (no `dict(...)` copy here) — so changing a row in `others` changes it in `data`. That's exactly what we want: `others` is just a filtered view. |
| `* 100` | `0.92` → `92.0` — "percent instead of fraction", a classic integration bug. Silver divides values > 1 by 100. |
| `row[column] = None` | Empty cell (missing value). The risk model fills these with neutral defaults (step 04). |

```python
    # --- risk events ---
    events = data["risk_events"]
    for row in events:
        if random.random() < 0.10:
            row["SEVERITY"] = random.choice(SEVERITY_VARIANTS[row["SEVERITY"]])
    print("MESS risk_events: ~10% severities as Sev-n / high / H / crit ...")
    events.append(dict(events[0], RISK_EVENT_ID=f"RE-{len(events) + 1:04d}", SUPPLIER_ID="SUP-777"))
    print("MESS risk_events: event for unknown supplier SUP-777")

    return data
```

| Line | Meaning |
|---|---|
| `SEVERITY_VARIANTS[row["SEVERITY"]]` | The list of variants for this row's real severity → one picked. |
| SUP-777 | Another orphan record for the join check. |
| `return data` | The dict of dirty tables. |

The printed `MESS …` lines are your **checklist for step 03**: each one must end up fixed in Silver
or explained in quarantine.

---

## Section 10 — the final `main()`

Replace your temporary `main()` with the real one:

```python
# =============================================================================
# 10. MAIN
# =============================================================================
def main() -> None:
    suppliers = build_suppliers()
    network = build_network(suppliers)
    parts = build_parts()
    qualifications = build_qualifications(parts, suppliers)
    purchase_orders, shipments = build_purchase_orders_and_shipments(qualifications)
    metrics = build_monthly_metrics(suppliers)
    events = build_risk_events(suppliers)

    clean = {
        "suppliers": suppliers,
        "supplier_network": network,
        "parts": parts,
        "part_qualifications": qualifications,
        "purchase_orders": purchase_orders,
        "shipments": shipments,
        "supplier_monthly_metrics": metrics,
        "risk_events": events,
    }
    dirty = inject_mess(clean)
    for name, rows in dirty.items():
        write_csv(name, rows)


if __name__ == "__main__":
    main()
```

| Line | Meaning |
|---|---|
| order of the `build_…` calls | Each depends on the previous ones (network needs suppliers, POs need qualifications…). It also fixes the order of `random` calls → reproducible output. |
| `purchase_orders, shipments = …` | Unpacks the 2 returned lists. |
| `clean = { … }` | All tables in one dict, keyed by file name — the same keys as `COLUMNS`. |
| `for name, rows in dirty.items(): write_csv(name, rows)` | One loop writes all 8 files; each file's header comes from `COLUMNS[name]`. |
| `if __name__ == "__main__":` | Runs `main()` only when this file is executed (`python -m generator.generate_raw_data`), not when another file imports it. |

---

## Expected output (if typed exactly)

```
MESS suppliers: duplicate rows for ['SUP-001', 'SUP-036']
MESS suppliers: spaces around name of SUP-028
...
MESS risk_events: event for unknown supplier SUP-777
raw/suppliers.csv: 42 rows
raw/supplier_network.csv: 49 rows
raw/parts.csv: 60 rows
raw/part_qualifications.csv: 107 rows
raw/purchase_orders.csv: 400 rows
raw/shipments.csv: 299 rows
raw/supplier_monthly_metrics.csv: 480 rows
raw/risk_events.csv: 298 rows
```

What was verified on this exact code:
- 40 distinct suppliers (+2 duplicates); SUP-007 is Tier 1, Avionics
- SUP-031 is used by 7 Tier 1s, including SUP-007
- 25 single-source parts, 6 of them AOG-critical (incl. P-0001, P-0002 → SUP-007)
- every Tier 1 is qualified for at least one part
- with the risk formula: 4 HIGH suppliers, and **SUP-007 is the only one "trending to high"**
  (current 66.1, slope +6.25/month, projected 72.4)
- two runs → identical files

If your counts differ: compare your code with this document section by section — usually a
`random.…` call in a different place or order. The story checks in step 02 (§2.15) still matter
more than the exact counts.

Next: write `generator/check_raw_data.py` (step 02, §2.15) and run the checkpoint.
