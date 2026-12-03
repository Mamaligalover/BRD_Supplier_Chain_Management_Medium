# 06 — API foundation: structure, auth, audit, read endpoints

## Goal
A FastAPI app split into routers, with demo authentication, an audit helper, and every **read**
endpoint from ARCHITECTURE.md §5 working in Swagger.

## Foundry equivalent
The Ontology's object APIs (Object Set queries, aggregations). Workshop widgets call these
implicitly; we call them explicitly from React.

## 6.1 Files
```
api/
  main.py            app, lifespan (driver), CORS for http://localhost:5173, include routers
  deps.py            get_db() and the current user dependency
  auth.py            roles + require_role()
  audit.py           write_audit(tx, ...)
  models.py          Pydantic response/request models
  util.py            to_plain() (Neo4j dates → ISO strings), from the course
  routers/dashboard.py  network.py  suppliers.py  parts.py  scenarios.py  escalations.py  audit.py
  services/simulation.py   (step 07)
```
Run: `.venv/bin/uvicorn api.main:app --reload --port 8000` from `ROOT`.

## 6.2 Routers (new compared to the course)
Each router file:
```python
from fastapi import APIRouter
router = APIRouter(prefix="/api/suppliers", tags=["Suppliers"])

@router.get("")
def list_suppliers(...): ...
```
and `main.py` does `app.include_router(suppliers.router)`.
(C#: one Controller per area, `[Route("api/suppliers")]`.)

## 6.3 Database access — `deps.py`
Keep one driver (created in `lifespan`, stored on `app.state.driver`). Provide a helper:
```python
def query(cypher: str, **params) -> list[dict]
```
that uses `driver.execute_query(...)` and returns `to_plain(record.data())` for each record.
For **actions** (step 07) you need a real transaction so the change and its audit entry commit
together — add a second helper:
```python
def write_tx(work):      # work = function(tx) -> result
    with driver.session() as s:
        return s.execute_write(work)
```
(C#: `using var tx = await session.BeginTransactionAsync(); ... await tx.CommitAsync();` —
`execute_write` also retries automatically on transient errors.)

## 6.4 Demo authentication — `auth.py`
Real Foundry permissions come from your identity provider. For the demo, the React app sends
two headers and the API trusts them (say this explicitly in the presentation):
```
X-User: alice.chen        X-Role: RISK_MANAGER
```
- `ROLES = ["VIEWER", "ANALYST", "RISK_MANAGER", "RISK_DIRECTOR"]` (order = power)
- dependency `current_user(x_user: str = Header("anonymous"), x_role: str = Header("VIEWER"))`
  returns a small object/dict; unknown role → 400
- `require_role(user, minimum)` → raises `HTTPException(403, "...requires RISK_DIRECTOR")` when
  `ROLES.index(user.role) < ROLES.index(minimum)`
FastAPI maps the parameter `x_user` to the header `X-User` automatically.

## 6.5 Audit — `audit.py`
```python
def write_audit(tx, *, action, user, object_type, object_id, before: dict | None, after: dict | None)
```
Creates `(:AuditEntry {auditId: randomUUID(), action, user, role, timestamp: datetime(),
objectType, objectId, before: <json string>, after: <json string>})` and links it
`-[:ABOUT]->` to the object (`MATCH (o {<key>: $objectId})` — pass the key name per type).
Use `json.dumps(before, default=str)` — Neo4j can't store nested maps as properties, so we store
JSON text. (BRD NFR *Auditability*: user, timestamp, before/after values.)

## 6.6 Read endpoints — what each must return
Build them router by router; test each in `/docs` before the next.

**Common filter pattern** (from Lesson 8), e.g. for suppliers:
```cypher
WHERE ($region IS NULL OR s.region = $region)
  AND ($tier IS NULL OR s.tier = $tier)
  AND ($risk IS NULL OR s.riskLevel = $risk)
```

### dashboard.py
- `summary` → `{aogCriticalPartsAtRisk, singleSourcePartsCount, activeEscalations, avgSupplierRiskScore}`.
  Four small Cypher aggregations; you may run them as one query with `CALL { … }` subqueries or as
  four calls. `activeEscalations` = cases whose status ≠ RESOLVED. Region filter applies to suppliers
  (and to parts through their primary supplier).
- `region-heatmap` → list of `{region, category, avgRiskScore, supplierCount}` (one cell per pair).
- `top-suppliers` → top N by `riskScore` desc, with `trendingToHigh` and `riskTrend`.
- `spend-by-category` → `{category, spend}` from POs, `orderDate` between `from` and `to`.
  Cypher dates: `WHERE po.orderDate >= date($from)`.
- `risk-trend` → `{month, avgRiskScore}` from `RiskScoreSnapshot` (or the `network_risk_trend` Gold
  table loaded as properties — your choice; Cypher over snapshots is simpler).

### network.py — one endpoint, graph shape
```json
{ "nodes": [{"id":"SUP-001","name":"…","tier":1,"riskScore":74.2,"riskLevel":"HIGH","region":"…",
              "category":"…","annualSpend":1200000,"tier2Dependents":0}],
  "edges": [{"source":"SUP-001","target":"SUP-031","component":"…"}] }
```
Filter the **nodes**, then return only edges whose both ends are in the filtered set.

### suppliers.py
`GET ""` (table), `GET /{id}` (+ `subSuppliers` list via `OPTIONAL MATCH … collect()`),
`/{id}/score-history`, `/{id}/parts` (with link props `leadTimeDays`, `unitCost`, `isPrimary`,
plus `isSingleSource` from the part), `/{id}/risk-events` (newest first, with `hasOpenCase`),
`/{id}/purchase-orders` (newest first, with shipment status). 404 when the supplier doesn't exist.

### parts.py
`GET ""` with filters `criticality`, `singleSource` (bool), `category`; `GET /{id}/suppliers`
(all qualified suppliers with lead time, cost, risk level — sorted primary first);
`GET /single-source-summary` → `{count, totalValue, aogCriticalCount}` where value =
Σ unit cost × units ordered in the last 12 months (or just Σ unit cost — decide and document it).

### escalations.py, audit.py
`GET /api/escalations` returns cards: `{caseId, title, status, priority, owner, supplierId,
supplierName, daysOpen}` — `daysOpen` = `duration.inDays(c.openedAt, date($asOf)).days`.
`GET /api/audit?objectId=` newest first.

## Checkpoint
- `/docs` lists all routers as separate groups.
- `GET /api/dashboard/summary` → plausible numbers (AOG at risk ≥ 2, single-source ≈ 24).
- `GET /api/network?tier=2` → only Tier 2 nodes and **no** edges (both ends must be in the set).
- `GET /api/suppliers/SUP-999` → 404.
- Sending header `X-Role: HACKER` → 400.
Commit: `"API foundation and read endpoints"`.
