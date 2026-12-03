# 12 — Page 4: Part Criticality & Sourcing

## Goal
| Req | What | Priority |
|---|---|---|
| FR-04.1 | Part table with criticality + single-source flag, conditional formatting | Must |
| FR-04.2 | Filters: criticality, single-source, category | Must |
| FR-04.3 | Qualified alternate suppliers for the selected part | Must |
| FR-04.4 | Lead time + unit cost comparison across qualified suppliers | Should |
| FR-04.5 | Single-source exposure summary (count + value) | Must |

## Foundry equivalent
Object Table with **conditional formatting**, filter widgets, a linked-objects table driven by the
selected part, and a chart comparing link properties.

## 12.1 Layout
```
[ Single-source summary: N parts · $X value · M AOG-critical ]          (FR-04.5)
[ Filters: Criticality ▾  Single-source ▾  Category ▾ ]                 (FR-04.2)
[ Parts table (left, 60%)               ][ Selected part panel (40%)  ]
                                         [  qualified suppliers table ]  (FR-04.3)
                                         [  lead time vs cost chart   ]  (FR-04.4)
```
Filters and `partId` in the URL (`useSearchParams`) — the dashboard's KPI link
`/parts?singleSource=true` and the profile's `/parts?partId=P-0012` must just work.

## 12.2 Conditional formatting (FR-04.1)
In `DataTable`, add an optional prop `rowClassName(row)` returning a class:
- `AOG_CRITICAL` **and** single-source → `row-danger` (light red background)
- `AOG_CRITICAL` or (`CRITICAL` and single-source) → `row-warning`
Plus cell-level: `CriticalityBadge`, a "Single source" tag, and the primary supplier's `RiskBadge`.
Sort default: danger rows first, then by criticality. Sorting is derived data:
`[...rows].sort(compareFn)` — copy first, because `sort()` mutates and React state must not be
mutated (same rule as "never `x = …`, always `setX`").

## 12.3 Selected part panel (FR-04.3, FR-04.4)
`useApi(() => getPartSuppliers(partId), [partId])` → qualified suppliers with `leadTimeDays`,
`unitCost`, `isPrimary`, `riskLevel`.
- Table: supplier (link to profile), primary ★, lead time, unit cost, cost **vs primary** in %
  (`(cost / primaryCost − 1) × 100`), risk badge. If only one row: a clear warning
  "No qualified alternate — single-source exposure".
- Chart (FR-04.4): Recharts `ScatterChart` with x = lead time, y = unit cost, one point per
  supplier, colour by risk level — "fast & cheap" is bottom-left. Or a grouped `BarChart`;
  scatter tells the trade-off better.

## Checkpoint
- Filter AOG-Critical + single-source → only red rows; count equals the summary's AOG number.
- Selecting a multi-sourced part shows 2–3 suppliers with % cost differences; a single-sourced
  part shows the warning.
- `/parts?partId=P-0012` opens with that part selected.
Commit: `"Page 4: Part Criticality & Sourcing"`.
