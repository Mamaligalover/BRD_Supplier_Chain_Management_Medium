# 13 — Page 5: Disruption Scenario Simulator

## Goal
| Req | What | Priority |
|---|---|---|
| FR-05.1 | Setup form (supplier + duration) that triggers the simulation **function** | Must |
| FR-05.2 | Table of affected parts | Must |
| FR-05.3 | Computed impact score | Must |
| FR-05.4 | History of previous scenarios, comparable | Should |
| FR-05.5 | AI mitigation recommendations | Should → step 15 |

## Foundry equivalent
A Workshop form bound to an **Action** that calls a **Function** (the simulation) and writes a
`DisruptionScenario` object; a history Object Table of past scenarios.

## 13.1 Layout
```
[ Setup: Supplier [searchable select] · Duration [slider 7–180 days + number] · Name · (Run) ]
[ Result: Impact score gauge 0–100 · affected parts · AOG parts without alternate · hit Tier 1 count ]
[ Affected parts table ]
[ Scenario history table (newest first) — click to load a past result ]
```
- Supplier select: options from `listSuppliers()`; show `name (SUP-xxx, Tier n)`.
  Pre-fill from `?supplierId=` (FR-03.10 lands here).
- Run → `POST /api/scenarios/actions/run` (ANALYST+; hide for VIEWER) → show the result and
  `reload()` the history.

## 13.2 Result widgets
- **Impact score** (FR-05.3): big number + coloured bar (green < 40, amber 40–69, red ≥ 70) and a
  one-line explanation generated in the UI, e.g.
  "11 parts affected, 3 AOG-critical with no alternate, across 6 Tier 1 suppliers."
  Executives need one number and one sentence.
- **Affected parts** (FR-05.2): `DataTable` — part, criticality, via supplier (which Tier 1),
  best alternate (or "None" in red), alternate lead time, part impact. Sort by impact desc.
  Row click → `/parts?partId=…`.

## 13.3 History and comparison (FR-05.4)
History table: name, supplier, duration, impact score, affected parts, created by, created at.
Clicking a row loads that scenario (`GET /api/scenarios/{id}`) into the result area.
**Compare**: let the user tick two scenarios and show them side by side (impact, AOG without
alternate, parts) — a simple two-column panel is enough. Demo idea: run SUP-031 (Tier 2) for 60
days vs a Tier 1 for 60 days → "the Tier 2 is 3× worse, and nobody could see it before".

## Checkpoint
- Running the same supplier with 14 vs 120 days gives a higher score for 120.
- SUP-031 (Tier 2) affects parts from ≥ 6 Tier 1 suppliers.
- New scenarios appear in history with your demo user as creator; VIEWER can see history but
  not run.
- The audit endpoint shows one entry per run.
Commit: `"Page 5: Disruption Scenario Simulator"`.
