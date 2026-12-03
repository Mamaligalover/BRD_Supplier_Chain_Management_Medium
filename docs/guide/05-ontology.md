# 05 — Ontology in Neo4j

## Goal
All object and link types from ARCHITECTURE.md §3 exist in Neo4j, loaded from Gold, plus a small
set of demo escalation cases so the board isn't empty. Re-running the loader never duplicates
anything and never deletes action-created objects.

## Foundry equivalent
**Ontology Manager**: define object types (with primary keys) and link types, and back them with
Gold datasets. Seed cases = objects created earlier by users through Actions.

## 5.1 `ontology/schema.cypher`
One `CREATE CONSTRAINT … IF NOT EXISTS … REQUIRE x.<key> IS UNIQUE` per object type (10 of them,
including `AuditEntry.auditId`). Also create these **indexes** (they speed up filters):
```
CREATE INDEX supplier_region IF NOT EXISTS FOR (s:Supplier) ON (s.region);
CREATE INDEX supplier_risk   IF NOT EXISTS FOR (s:Supplier) ON (s.riskLevel);
CREATE INDEX part_crit       IF NOT EXISTS FOR (p:Part)     ON (p.criticality);
CREATE INDEX case_status     IF NOT EXISTS FOR (c:EscalationCase) ON (c.status);
```
Apply it from the loader (split the file on `;` and run each statement) so setup is one command.

## 5.2 `ontology/db.py` — shared connection
- load `.env` with `python-dotenv` (`load_dotenv(ROOT / ".env")`)
- `get_driver()` → `GraphDatabase.driver(uri, auth=(user, password))`
The API (step 06) will import this same module — one place for connection settings.

## 5.3 `ontology/load_ontology.py`
Reuse the Lesson 7 pattern: `gold_rows(path, columns)` (with the `Decimal → double` fix) and one
Cypher string per object type using `UNWIND $rows AS row MERGE … SET …`.

### Load order (nodes before the links that point to them)
1. `Supplier` ← `gold/suppliers`
2. `SOURCES_FROM` ← `gold/supplier_network`
   ```
   UNWIND $rows AS row
   MATCH (t1:Supplier {supplierId: row.tier1_supplier_id})
   MATCH (t2:Supplier {supplierId: row.tier2_supplier_id})
   MERGE (t1)-[r:SOURCES_FROM]->(t2)
   SET r.componentSupplied = row.component_supplied
   ```
3. `Part` ← `gold/parts`
4. `QUALIFIED_FOR` ← `gold/part_qualifications` (properties **on the relationship**:
   `leadTimeDays`, `unitCost`, `isPrimary`)
5. `RiskScoreSnapshot` + `HAS_SCORE` ← `gold/supplier_score_history`
6. `PurchaseOrder` + `PLACED_WITH` + `FOR_PART` ← `gold/purchase_orders`
7. `Shipment` + `FULFILLS` ← `gold/shipments`
8. `RiskEvent` + `RECORDED_AGAINST` ← `gold/risk_events`

### Details that matter
- **Dates**: send them as ISO strings and convert in Cypher: `SET po.orderDate = date(row.order_date)`.
  Convert in `gold_rows` with `date_format(col, "yyyy-MM-dd")` for every `date` column — the
  driver can send Python dates too, but strings keep it explicit.
- **Batching**: send rows in chunks of 1000 (`for i in range(0, len(rows), 1000)`). Not needed for
  our size, but it's how a real loader avoids huge transactions — mention it in the demo.
- **Do not wipe the database** (unlike Lesson 7). `MERGE` makes re-runs safe, and wiping would
  delete escalation cases created through actions.
- **Pipeline-owned vs action-owned risk events**: feed events get `source = 'FEED'`; the API will
  create `source = 'USER'`. The loader only touches the ones it loads (by id).
- Print counters per step (nodes created, relationships created, properties set).

## 5.4 `ontology/seed_demo_cases.py` (run once)
Creates ~8 `EscalationCase` nodes spread across all 5 statuses, each `RAISED_FROM` a real HIGH or
CRITICAL `RiskEvent` and `CONCERNS` its supplier, with owners (use 3 demo names), priorities
(P1/P2/P3) and `openedAt` dates 3–60 days before AS_OF. Add 1–2 `CorrectiveAction`s on cases that
are in CORRECTIVE_ACTION or later. Give every created node an `AuditEntry` with `user = "seed"`.
Use `MERGE` on fixed ids (`EC-0001` …) so running it twice is harmless.

## 5.5 Add the loader to `run_pipeline.py`
Last stage: `load_ontology.main()`. Now one command goes raw → ontology.

## Checkpoint
```bash
JAVA_HOME=/opt/homebrew/opt/openjdk@21 .venv/bin/python -m pipeline.run_pipeline
.venv/bin/python -m ontology.seed_demo_cases
```
In Neo4j Browser:
```cypher
CALL db.schema.visualization()                         // should match ARCHITECTURE §3.2
MATCH (n) RETURN labels(n)[0] AS type, count(*) ORDER BY type
MATCH (t1:Supplier)-[:SOURCES_FROM]->(t2:Supplier) WITH t2, count(t1) AS n
  WHERE n >= 2 RETURN t2.name, n ORDER BY n DESC         // concentration risk: SUP-031 on top
MATCH (p:Part {criticality:'AOG_CRITICAL', isSingleSource:true})<-[:QUALIFIED_FOR]-(s)
  RETURN p.name, s.name, s.riskLevel                     // the demo's scariest table
```
Run the pipeline a **second** time: node counts must not change, and the 8 seed cases must
still be there. Commit: `"Ontology: schema, loader, demo cases"`.
