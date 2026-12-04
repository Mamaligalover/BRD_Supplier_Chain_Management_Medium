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

EVENT_TYPES = ["FINANCIAL", "QUALITY", "DELIVERY", "GEOPOLITICAL", "CAPACITY", "CYBER"]
EVENT_DESCRIPTIONS = {
    "FINANCIAL": ["Credit rating downgraded by agency", "Late payments to own sub-suppliers reported"],
    "QUALITY": ["Batch failed incoming inspection", "Customer escape: non-conforming part found in assembly"],
    "DELIVERY": ["Repeated missed ship dates on open orders", "Capacity constraint delaying deliveries"],
    "GEOPOLITICAL": ["New export restriction affecting raw material", "Regional instability near main plant"],
    "CAPACITY": ["Key production line down for maintenance", "Loss of skilled labour at main site"],
    "CYBER": ["Ransomware incident disrupted ERP", "Phishing breach reported by supplier"],
}

# --- the demo story ----------------------------------------------------------
STORY_TRENDING = "SUP-007"          # MEDIUM today, projected HIGH in 30 days
HUB_TIER2 = "SUP-031"               # Tier 2 used by >= 7 Tier 1 suppliers
HUB2_TIER2 = "SUP-034"              # Tier 2 used by >= 4 Tier 1 suppliers
HIGH_RISK = {"SUP-003", "SUP-012", "SUP-019", "SUP-031"}
MEDIUM_RISK = {"SUP-005", "SUP-010", "SUP-015", "SUP-022", "SUP-028", "SUP-034", "SUP-037"}
STORY_PARTS = ["P-0001", "P-0002"]  # AOG-critical, single-sourced to SUP-007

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


def write_csv(name: str, rows: list[dict]) -> None:
    """Write data/raw/<name>.csv with the header from COLUMNS."""
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{name}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS[name])
        writer.writeheader()
        writer.writerows(rows)
    print(f"raw/{name}.csv: {len(rows)} rows")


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

    # 2. at least 4 AOG-critical parts must be single-sourced
    aog_ids = [p["PART_NUMBER"] for p in parts if p["CRITICALITY"] == "AOG-Critical"]
    single_aog = [pid for pid in aog_ids if len(by_part[pid]) == 1]
    for pid in aog_ids:
        if len(single_aog) >= 4:
            break
        if len(by_part[pid]) > 1:
            by_part[pid] = by_part[pid][:1]          # keep only the primary
            single_aog.append(pid)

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

    # --- part qualifications ---
    quals = data["part_qualifications"]
    for row in random.sample(quals, 12):
        row["IS_PRIMARY"] = random.choice(["yes", "1"]) if row["IS_PRIMARY"] == "Y" else random.choice(["n", "no", "0"])
    print("MESS part_qualifications: IS_PRIMARY as yes/1/n/no/0 in 12 rows")
    quals.append(dict(quals[0], SUPPLIER_ID="SUP-999", IS_PRIMARY="N"))
    print("MESS part_qualifications: row for unknown supplier SUP-999")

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

    # --- risk events ---
    events = data["risk_events"]
    for row in events:
        if random.random() < 0.10:
            row["SEVERITY"] = random.choice(SEVERITY_VARIANTS[row["SEVERITY"]])
    print("MESS risk_events: ~10% severities as Sev-n / high / H / crit ...")
    events.append(dict(events[0], RISK_EVENT_ID=f"RE-{len(events) + 1:04d}", SUPPLIER_ID="SUP-777"))
    print("MESS risk_events: event for unknown supplier SUP-777")

    return data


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
