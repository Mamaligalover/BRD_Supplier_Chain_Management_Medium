# 03 — Bronze and Silver

## Goal
`pipeline/bronze.py` and `pipeline/silver.py`: 8 clean, typed Silver tables, plus quarantine
tables with the rejected rows and the reason.

## Foundry equivalent
Raw datasets → cleaning **transforms** (Pipeline Builder or a Code Repository) → clean datasets.
Quarantine = Foundry *data expectations* that route failing rows away. (BRD NFR *Data Quality*.)

## 3.1 `pipeline/bronze.py`
For each CSV in `data/raw/`:
- read with `header=True`, **all columns as string** (no `inferSchema`)
- add `_ingested_at` (`F.current_timestamp()`) and `_source_file`
- write Parquet to `data/bronze/<name>` with `mode("overwrite")`
- print `bronze/<name>: N rows`

Write it as a loop over a list of file names (the course version is a good start), and a
`main()` function so `run_pipeline.py` can call it later.

## 3.2 `pipeline/silver_helpers.py`
Reuse and extend the helpers from the course (`lesson04_helpers.py`):
- `trim_all_strings(df)` — trim + empty string → NULL
- `split_valid_rejected(df, rules)` — returns `(valid, rejected)`; rejected has `_reject_reason`
- `write_silver(valid, rejected, name)` — writes `silver/<name>` and `quarantine/<name>`
- **new** `parse_date(col)` — `coalesce` of `try_to_date` with `yyyy-MM-dd` and `MM/dd/yyyy`
- **new** `parse_money(col)` — remove `$` and `,` with `regexp_replace`, then `try_cast("decimal(14,2)")`
- **new** `normalize(col, mapping: dict, default=None)` — builds a chained `F.when` from a dict
  (e.g. `{"north america": "North America", "apac": "Asia-Pacific", ...}`), matching on
  `lower(trim(col))`. You will use it for regions, criticality, severity, status, Y/N flags.
  Hint: loop over `mapping.items()` and wrap the expression like `split_valid_rejected` does.

## 3.3 `pipeline/silver.py` — one function per table
Each function: read Bronze → rename to snake_case → clean → types → rules → dedupe → write.

| Silver table | Primary key | Cleaning | Rules → quarantine |
|---|---|---|---|
| `suppliers` | `supplier_id` | trim; `normalize` region; tier → int; spend → decimal | missing id; tier not in (1,2); region not in REGIONS |
| `supplier_network` | (`tier1_supplier_id`, `tier2_supplier_id`) | trim | either id not in suppliers (**join check**, see below) |
| `parts` | `part_id` | criticality → `AOG_CRITICAL`/`CRITICAL`/`STANDARD`; cost `try_cast` | missing id; unknown criticality |
| `part_qualifications` | (`part_id`, `supplier_id`) | `is_primary` → boolean; lead time → int; cost → decimal | unknown supplier or part (join check); lead time ≤ 0 |
| `purchase_orders` | `po_id` | `parse_date`; `parse_money`; quantity → int; status upper | quantity ≤ 0; unknown supplier/part |
| `shipments` | `shipment_id` | 3 dates with `parse_date`; status upper + `_` | delivered before shipped; unknown PO |
| `supplier_monthly_metrics` | (`supplier_id`, `month`) | on-time: if value > 1 → divide by 100; casts | on-time outside 0–1 after fix; health outside 0–100 |
| `risk_events` | `risk_event_id` | severity → LOW/MEDIUM/HIGH/CRITICAL (`Sev-3`→HIGH, `H`→HIGH…); `parse_date` | unknown severity; unknown supplier |

### Join check (new technique — referential integrity)
"Unknown supplier" can't be checked row by row; you need the suppliers table. Use a
**left anti join** — it returns rows from the left table that have **no** match on the right:
```python
known = spark.read.parquet(str(SILVER / "suppliers")).select("supplier_id")
orphans = df.join(known, "supplier_id", "left_anti")      # rows with an unknown supplier_id
valid   = df.join(known, "supplier_id", "left_semi")      # rows with a known one
```
C#: `left_anti` = `df.Where(x => !known.Contains(x.SupplierId))`. Add `_reject_reason` to
`orphans` with `F.lit(...)` and `union` them with the other rejected rows.
→ Because of this, **suppliers and parts must be built first**; order your `main()` accordingly.

## Checkpoint
```bash
JAVA_HOME=/opt/homebrew/opt/openjdk@21 .venv/bin/python -m pipeline.bronze
JAVA_HOME=/opt/homebrew/opt/openjdk@21 .venv/bin/python -m pipeline.silver
```
(`-m pipeline.silver` runs it as a module so `from pipeline.common import ...` works.)

Every problem you injected in step 02 must show up either **fixed** in Silver or **explained** in
quarantine. Verify with a tiny script or the course's `profile_data.py` (copy it):
- `silver/suppliers` = exactly 40 rows, 5 distinct regions
- `quarantine/part_qualifications` contains the `SUP-999` row with its reason
- `quarantine/purchase_orders` = the 3 bad quantities
- no `on_time_rate` > 1 in Silver
Commit: `"Bronze and Silver layers"`.
