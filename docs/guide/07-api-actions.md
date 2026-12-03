# 07 — Actions and the simulation function

## Goal
The 5 governed actions from ARCHITECTURE.md §5, each validated, permissioned, transactional and
audited — and the disruption simulation function behind "run scenario".
Covers FR-03.8, FR-03.9, FR-05.1–05.4, FR-06.3, FR-06.4 and NFR *Auditability*.

## Foundry equivalent
**Ontology Actions** (with submission criteria + permissions) and a **Function** (the simulation)
called by an action. Each action's log in Foundry = our `AuditEntry`.

## 7.1 The action template (every action follows it)
```
1. parse + validate the body             → 422 (Pydantic does most of it)
2. require_role(user, MINIMUM)           → 403
3. load the current object               → 404
4. check the business rule               → 409
5. inside ONE write transaction:
     - apply the change (MATCH … SET / CREATE)
     - write_audit(tx, before=…, after=…)
6. return the updated object
```
Steps 5's single transaction is the point: either the change **and** its audit both happen, or
neither does. Test it by raising an exception right after the change — nothing must be saved.

## 7.2 The actions

### A. Flag risk event — `POST /api/suppliers/{id}/actions/flag-risk-event` (ANALYST+)
Body: `{type, severity, description}` — use `Literal["FINANCIAL", …]` in Pydantic so invalid values
give 422 automatically; `description: str = Field(min_length=10)`.
Creates `RiskEvent {riskEventId, type, severity, eventDate: date(), description, source:'USER',
createdBy}` `-[:RECORDED_AGAINST]->` supplier.
Id generation: query the max existing `RE-` number inside the transaction and add 1, or use
`randomUUID()` — explain your choice (sequential ids are nicer to read in a demo).

### B. Open escalation — `POST /api/risk-events/{id}/actions/open-escalation` (RISK_MANAGER+)
Body: `{priority: P1|P2|P3, owner, title}`.
Rule: 409 if this risk event already has a case that is not RESOLVED
(`MATCH (re)<-[:RAISED_FROM]-(c:EscalationCase) WHERE c.status <> 'RESOLVED'`).
Creates the case in status `FLAGGED`, links `RAISED_FROM` the event and `CONCERNS` the supplier.

### C. Advance case — `POST /api/escalations/{id}/actions/advance` (RISK_MANAGER+)
Body: `{toStatus, comment}`. Allowed transitions — keep them in a dict in Python:
```python
NEXT = {
  "FLAGGED": {"INVESTIGATING"},
  "INVESTIGATING": {"CORRECTIVE_ACTION"},
  "CORRECTIVE_ACTION": {"EXECUTIVE_ESCALATION", "RESOLVED"},
  "EXECUTIVE_ESCALATION": {"RESOLVED"},
  "RESOLVED": set(),
}
```
- 409 if `toStatus not in NEXT[current]`
- 403 if `toStatus == "EXECUTIVE_ESCALATION"` and role < RISK_DIRECTOR (FR-06.3 "elevated permissions")
- 409 if moving to RESOLVED with **zero** corrective actions (a sensible extra rule — mention it)
- sets `status`, `updatedAt = datetime()`, and `resolvedAt` when RESOLVED

### D. Add corrective action — `POST /api/escalations/{id}/actions/add-corrective-action` (RISK_MANAGER+)
Body: `{description (min 10), owner, dueDate (date, not in the past)}`. 409 if the case is RESOLVED.
Creates `CorrectiveAction {status:'OPEN', createdAt}` `-[:ADDRESSES]->` case.

### E. Run scenario — `POST /api/scenarios/actions/run` (ANALYST+)
Body: `{supplierId, durationDays (1–365), name?}`. Calls the simulation function (7.3), stores the
result as a `DisruptionScenario` with `AFFECTS` links, audits it, returns the scenario with its
affected parts.

## 7.3 The simulation function — `api/services/simulation.py`

```python
def simulate(tx, supplier_id: str, duration_days: int) -> dict
```

**1. Find affected parts** (one Cypher query, two cases):
- Tier 1 supplier → the parts it is `QUALIFIED_FOR`.
- Tier 2 supplier → parts of **every Tier 1 that sources from it** (that's the multi-tier insight:
  disrupting one Tier 2 can hit many Tier 1s at once).
  ```cypher
  MATCH (d:Supplier {supplierId:$id})
  OPTIONAL MATCH (d)-[:QUALIFIED_FOR]->(p1:Part)
  OPTIONAL MATCH (t1:Supplier)-[:SOURCES_FROM]->(d)
  OPTIONAL MATCH (t1)-[:QUALIFIED_FOR]->(p2:Part)
  WITH d, collect(DISTINCT p1) + collect(DISTINCT p2) AS parts, collect(DISTINCT t1) AS hitT1
  UNWIND parts AS p
  …
  ```
  The set of **disrupted suppliers** = the supplier itself + (for Tier 2) all Tier 1s that use it.
  Keep, for every affected part, **which** disrupted supplier makes it (`viaSupplierId`) — the
  simulator's table shows it (step 13). Tip: instead of the two `collect`s, return rows
  `(part, viaSupplier)` from a `UNION` of the Tier 1 case and the Tier 2 case — easier to read.

**2. For each affected part, find an alternate**: a qualified supplier **not** in the disrupted set
and not `riskLevel = 'HIGH'`. Take the one with the shortest lead time.

**3. Score each part** (write this table in your code as a comment):
```
criticality weight:  AOG_CRITICAL 10 · CRITICAL 5 · STANDARD 1
coverage factor:     no alternate → 1.0
                     alternate exists → min(1, alternateLeadTime / durationDays) × 0.5
                     (a slow alternate during a short disruption barely helps)
duration factor:     min(1, durationDays / 90)
part impact = weight × coverage × duration factor
```

**4. Scenario impact score (0–100)** = `min(100, Σ part impact / Σ weights of affected parts × 100)`;
also return `aogPartsWithoutAlternate` (the number leadership cares about).

Do the scoring in **Python** after fetching the rows (easier to read and unit-test than Cypher).

**5. Unit test it** — new and worth showing: `tests/test_simulation.py` with `pytest`, calling a
pure function `score_parts(rows, duration_days)` with hand-made rows (no database). Example cases:
single-source AOG part, 90 days → impact 10; same part with a 30-day alternate → 10 × (30/90 × 0.5) × 1.
Install: `uv pip install --python .venv/bin/python pytest`; run `.venv/bin/python -m pytest`.

## Checkpoint (Swagger, with headers — use "Try it out")
1. Flag a risk event as `ANALYST` → 200; as `VIEWER` → 403; with `severity: "BAD"` → 422.
2. Open a case from it → 200; open again → 409.
3. Advance FLAGGED → CORRECTIVE_ACTION directly → 409; → INVESTIGATING → 200.
4. Advance to EXECUTIVE_ESCALATION as RISK_MANAGER → 403; as RISK_DIRECTOR → 200.
5. Run a scenario on SUP-031 (Tier 2), 60 days → affected parts come from ≥ 6 Tier 1 suppliers;
   same on a Tier 1 → far fewer.
6. `GET /api/audit?objectId=<case id>` → one entry per step, with before/after.
7. `pytest` passes. Commit: `"Governed actions and disruption simulation"`.
