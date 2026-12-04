# Build Guide — how to use it

You build everything by hand. Each guide file is one step and has the same shape:

- **Goal** — what exists when you're done, and which BRD requirements it covers
- **Foundry equivalent** — how to explain this step in the presentation
- **Steps** — files to create, what to put in them, specs, hints, small code fragments
- **Checkpoint** — exact commands and the output you should see. Don't move on until it passes.

Code fragments are hints, not full solutions. When a step says *"write a function that …"*,
write it yourself; ask for help when stuck (paste the error and the code).

## Order

| # | File | Phase (BRD §10) | Priority |
|---|---|---|---|
| 01 | [01-setup.md](01-setup.md) | Foundation | — |
| 02 | [02-raw-data.md](02-raw-data.md) + line-by-line code: [02a-generator-walkthrough.md](02a-generator-walkthrough.md) | Foundation | Must |
| 03 | [03-bronze-silver.md](03-bronze-silver.md) | Foundation | Must |
| 04 | [04-gold-and-risk-model.md](04-gold-and-risk-model.md) | Foundation | Must |
| 05 | [05-ontology.md](05-ontology.md) | Foundation | Must |
| 06 | [06-api-foundation.md](06-api-foundation.md) | Core | Must |
| 07 | [07-api-actions.md](07-api-actions.md) | Core / Extended | Must |
| 08 | [08-web-foundation.md](08-web-foundation.md) | Core | Must |
| 09 | [09-page-dashboard.md](09-page-dashboard.md) | Core — page 1 | Must/Should |
| 10 | [10-page-network.md](10-page-network.md) | Core — page 2 | Must/Should |
| 11 | [11-page-supplier-profile.md](11-page-supplier-profile.md) | Core — page 3 | Must/Should |
| 12 | [12-page-parts.md](12-page-parts.md) | Extended — page 4 | Must/Should |
| 13 | [13-page-simulator.md](13-page-simulator.md) | Extended — page 5 | Must/Should |
| 14 | [14-page-escalations.md](14-page-escalations.md) | Extended — page 6 | Must/Should |
| 15 | [15-ai-assistant.md](15-ai-assistant.md) | AI & Rollout — page 7 | Should/Could (optional) |
| 16 | [16-demo-script.md](16-demo-script.md) | Rollout | — |

Read [../ARCHITECTURE.md](../ARCHITECTURE.md) first: every later step refers to its ontology,
risk model and API tables.

## Conventions used everywhere

- **Project root**: `~/BRD_Supplier_Chain_Management_Medium` (written `ROOT` below).
- **Python**: always `ROOT/.venv/bin/python` (Python 3.12). Spark needs
  `JAVA_HOME=/opt/homebrew/opt/openjdk@21`.
- **Names**: Spark/Parquet columns `snake_case`; Neo4j properties and JSON `camelCase`;
  IDs uppercase with a prefix (`SUP-001`, `P-0001`, `PO-00001`, `SH-00001`, `RE-0001`, `EC-0001`).
- **Dates**: ISO `YYYY-MM-DD`. The "as-of" date for all calculations is **2026-11-30**
  (one constant, `AS_OF`, defined once in `pipeline/common.py`).
- **Never** put big dependency folders in iCloud-synced Documents without `.nosync`
  (Spark hung for this reason in the course) — see 01-setup.
- Commit to git after every checkpoint that passes.
