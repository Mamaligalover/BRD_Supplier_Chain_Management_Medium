# Aircraft Parts Supplier Risk & Resilience Control Tower — Architecture

This is a local, open-source re-implementation of the BRD
*"Aircraft Parts Supplier Risk & Resilience Control Tower"* (Palantir Foundry Workshop implementation).
Every Foundry building block in the BRD is mapped to a component you build yourself, so you can
explain each layer in Foundry terms during the presentation.

---

## 1. Foundry → this project

| Foundry concept (BRD) | This project | Folder |
|---|---|---|
| Source system feeds (ERP, procurement, supplier finance) | Generated CSV files with realistic, deliberately messy data | `data/raw/` |
| Pipeline Builder / Code Repositories transforms | PySpark jobs | `pipeline/` |
| Datasets (raw → clean → business-ready) | Medallion layers: Bronze → Silver → Gold (Parquet) | `data/bronze`, `data/silver`, `data/gold` |
| **Model Studio** predictive risk score | PySpark risk model (`risk-v1`): weighted score + 6-month trend + 30-day projection, versioned | `pipeline/risk_model.py` |
| Ontology Manager (object types, link types) | Neo4j labels + relationship types + uniqueness constraints | `ontology/` |
| Object-backing datasets | Loader that `MERGE`s Gold tables into Neo4j | `ontology/load_ontology.py` |
| Writeback objects (cases, actions, scenarios) | Nodes created only by API actions (never by the pipeline) | Neo4j |
| **Ontology Actions** (governed, permissioned) | FastAPI `POST .../actions/...` endpoints with validation + role checks | `api/routers/` |
| Action audit log | `(:AuditEntry)` nodes written by every action | `api/audit.py` |
| Functions (e.g. simulation function) | Python service function called by an action | `api/services/simulation.py` |
| Role-based permissioning | Demo user switcher → `X-User` / `X-Role` headers → API role checks | `api/auth.py`, `web/src/auth/` |
| **AIP Logic** functions / **AIP Agent Studio** | Claude API called from the backend with ontology data as context (Phase 4, optional) | `api/services/ai.py` |
| **Workshop** application (7 pages, widgets) | React app (Vite) with React Router, Recharts, Cytoscape.js | `web/` |

---

## 2. System diagram

```
 ┌──────────────────────────── DATA PLATFORM (batch) ─────────────────────────────┐
 │                                                                                 │
 │  data/raw/*.csv ──► Bronze ──► Silver ──► Gold ──┬──► risk model (risk-v1)      │
 │  (generator)       (as-is)   (clean,   (business │      writes gold/supplier_    │
 │                     +meta)   typed,     tables)  │      score_history, current  │
 │                              quarantine)         ▼                              │
 │                                        ontology/load_ontology.py (MERGE)       │
 └──────────────────────────────────────────────────┬──────────────────────────────┘
                                                    ▼
 ┌──────────────────────────── ONTOLOGY (Neo4j) ──────────────────────────────────┐
 │  Supplier · Part · PurchaseOrder · Shipment · RiskEvent · RiskScoreSnapshot    │
 │  DisruptionScenario · EscalationCase · CorrectiveAction · AuditEntry           │
 └──────────────────────────────────────────────────┬──────────────────────────────┘
                                                    ▼  Cypher (bolt :7687)
 ┌──────────────────────────── API (FastAPI :8000) ───────────────────────────────┐
 │  Objects (GET)   dashboard · network · suppliers · parts · escalations · audit │
 │  Actions (POST)  flag risk event · open case · advance case · corrective action │
 │                  run disruption scenario                                        │
 │  Functions       simulation · (AI summaries / assistant — Phase 4)              │
 │  Cross-cutting   auth (roles) · audit log · error handling                      │
 └──────────────────────────────────────────────────┬──────────────────────────────┘
                                                    ▼  HTTP/JSON
 ┌──────────────────────────── WORKSHOP (React :5173) ────────────────────────────┐
 │  1 Executive Risk Dashboard   2 Supplier Network Explorer   3 Supplier Profile │
 │  4 Part Criticality & Sourcing 5 Disruption Simulator  6 Escalation Board       │
 │  7 AI Supply Risk Assistant                                                     │
 └─────────────────────────────────────────────────────────────────────────────────┘
```

**Rule that keeps the architecture clean (same as Foundry):**
- The **pipeline** owns *observed* data (suppliers, parts, orders, shipments, risk events, scores).
  It can be re-run at any time.
- **Actions** own *decisions* (escalation cases, corrective actions, scenarios, user-flagged risk events).
  The pipeline must never delete them. → The loader `MERGE`s; it never wipes the database.

---

## 3. Ontology (object types and link types)

### 3.1 Object types

| Object type | Primary key | Key properties | Created by |
|---|---|---|---|
| `Supplier` | `supplierId` | name, tier (1/2), region, country, category, qualificationStatus, annualSpend, riskScore, riskLevel, riskTrend, projectedRiskScore30d, trendingToHigh, financialHealth, onTimeRate, qualityPpm, modelVersion, tier2Dependents (Tier 2 only: how many Tier 1s use it) | pipeline |
| `Part` | `partId` | name, category, criticality (AOG_CRITICAL / CRITICAL / STANDARD), unitCost, qualifiedSupplierCount, isSingleSource, primarySupplierId, atRisk | pipeline |
| `PurchaseOrder` | `poId` | orderDate, quantity, unitPrice, amount, status | pipeline |
| `Shipment` | `shipmentId` | shipDate, promisedDate, deliveredDate, status, daysLate, isLate | pipeline |
| `RiskEvent` | `riskEventId` | type (FINANCIAL / QUALITY / DELIVERY / GEOPOLITICAL / CAPACITY / CYBER), severity (LOW/MEDIUM/HIGH/CRITICAL), eventDate, description, source (FEED / USER) | pipeline **and** action |
| `RiskScoreSnapshot` | `snapshotId` (`SUP-001-2026-11`) | month, riskScore, financialHealth, onTimeRate, qualityPpm, modelVersion | pipeline (model) |
| `DisruptionScenario` | `scenarioId` | durationDays, impactScore, affectedPartCount, createdBy, createdAt | action |
| `EscalationCase` | `caseId` | title, status, priority, owner, openedAt, updatedAt, resolvedAt | action (+ demo seed) |
| `CorrectiveAction` | `actionId` | description, owner, dueDate, status, createdAt | action (+ demo seed) |
| `AuditEntry` | `auditId` | action, user, role, timestamp, objectType, objectId, before (JSON), after (JSON) | every action |

`RiskScoreSnapshot` is a *time-series* object: Foundry would store it as a time series property;
in Neo4j we store one node per supplier per month (12 months of history).

### 3.2 Link types

```
(Supplier tier 1)-[:SOURCES_FROM]->(Supplier tier 2)          multi-tier network (FR-02, FR-03.6)
(Supplier)-[:QUALIFIED_FOR {leadTimeDays, unitCost, isPrimary}]->(Part)   sourcing + alternates (FR-04)
(PurchaseOrder)-[:PLACED_WITH]->(Supplier)
(PurchaseOrder)-[:FOR_PART]->(Part)
(Shipment)-[:FULFILLS]->(PurchaseOrder)
(RiskEvent)-[:RECORDED_AGAINST]->(Supplier)
(Supplier)-[:HAS_SCORE]->(RiskScoreSnapshot)
(EscalationCase)-[:RAISED_FROM]->(RiskEvent)                  signal → workflow chain (FR-03.9)
(EscalationCase)-[:CONCERNS]->(Supplier)
(CorrectiveAction)-[:ADDRESSES]->(EscalationCase)
(DisruptionScenario)-[:SIMULATES]->(Supplier)
(DisruptionScenario)-[:AFFECTS {impact, hasAlternate}]->(Part)
(AuditEntry)-[:ABOUT]->(any object)
```

**Why `leadTimeDays` and `unitCost` live on the `QUALIFIED_FOR` link:** they describe *one supplier
making one part*, not the part or the supplier alone (same idea as `STOCKED_AT {quantity}` in Lesson 1).

**Single-source:** a part is single-sourced when exactly **one** `QUALIFIED_FOR` link points to it.
Computed in Gold (`isSingleSource`), so tables and filters stay fast.

**Concentration risk:** a Tier 2 supplier with **two or more** incoming `SOURCES_FROM` links.
Cypher: `MATCH (t1:Supplier)-[:SOURCES_FROM]->(t2) WITH t2, count(t1) AS n WHERE n >= 2 RETURN t2, n`.

---

## 4. The risk model ("Model Studio" substitute) — `risk-v1`

Inputs per supplier per month (from Gold): financial health (0–100, higher = healthier),
on-time delivery rate (0–1), quality defects (PPM), and severity-weighted risk events in that month.

```
monthly_risk_score = 100 × ( 0.35 × (1 − financialHealth/100)
                           + 0.30 × (1 − onTimeRate)
                           + 0.20 × min(qualityPpm / 5000, 1)
                           + 0.15 × min(weightedRiskEvents / 10, 1) )
severity weights: LOW 1 · MEDIUM 2 · HIGH 4 · CRITICAL 8
```

- **riskLevel**: HIGH ≥ 70 · MEDIUM 40–69 · LOW < 40
- **riskTrend**: slope of a least-squares line through the last 6 monthly scores (points per month)
- **projectedRiskScore30d** = latest score + slope (one month ahead), clamped to 0–100
- **trendingToHigh** = current < 70 **and** projected ≥ 70 → this is the "predictive" signal the BRD
  KPI asks for (≥ 30 days advance notice)
- **modelVersion** = `"risk-v1"` stored on every snapshot (BRD *Model Governance*: version-controlled)

It is deliberately transparent (a formula, not a black box), so in the demo you can show *why* a
supplier is high risk. In Foundry the Data Science team would train it in Model Studio; the
ontology contract (`riskScore`, `riskLevel`, history) would be identical.

---

## 5. API design

All routes are under `/api`. Every **action** checks the role, validates the business rule,
writes the change and an `AuditEntry` **in one transaction**, and returns the updated object.

### Objects (read)
| Method & path | Screen | BRD |
|---|---|---|
| `GET /dashboard/summary?region=&from=&to=` | 1 | FR-01.1, 01.7 |
| `GET /dashboard/region-heatmap?region=&from=&to=` | 1 | FR-01.2 |
| `GET /dashboard/top-suppliers?limit=10&region=` | 1 | FR-01.3 |
| `GET /dashboard/spend-by-category?region=&from=&to=` | 1 | FR-01.4 |
| `GET /dashboard/risk-trend?region=&from=&to=` | 1 | FR-01.5 |
| `GET /network?region=&category=&tier=&risk=` (nodes + edges) | 2 | FR-02.1–02.2 |
| `GET /suppliers?region=&category=&tier=&risk=` | 2 | FR-02.3 |
| `GET /suppliers/{id}` (properties + sub-suppliers) | 3 | FR-03.1, 03.6 |
| `GET /suppliers/{id}/score-history` | 3 | FR-03.2, 03.3 |
| `GET /suppliers/{id}/parts` · `/risk-events` · `/purchase-orders` | 3 | FR-03.4, 03.5, 03.11 |
| `GET /parts?criticality=&singleSource=&category=` | 4 | FR-04.1–04.2 |
| `GET /parts/{id}/suppliers` (qualified + lead time + cost) | 4 | FR-04.3–04.4 |
| `GET /parts/single-source-summary` | 4 | FR-04.5 |
| `GET /scenarios` · `GET /scenarios/{id}` | 5 | FR-05.4 |
| `GET /escalations?owner=&priority=&supplierId=` | 6 | FR-06.1–06.2, 06.5 |
| `GET /audit?objectId=` | all | NFR Auditability |

### Actions (write)
| Method & path | Rule enforced | Role | BRD |
|---|---|---|---|
| `POST /suppliers/{id}/actions/flag-risk-event` | type + severity valid, description ≥ 10 chars | ANALYST+ | FR-03.8 |
| `POST /risk-events/{id}/actions/open-escalation` | only one open case per risk event | RISK_MANAGER+ | FR-03.9 |
| `POST /escalations/{id}/actions/advance` | only to the **next** status; `EXECUTIVE_ESCALATION` needs RISK_DIRECTOR | RISK_MANAGER+ | FR-06.3 |
| `POST /escalations/{id}/actions/add-corrective-action` | case not RESOLVED; owner + due date required | RISK_MANAGER+ | FR-06.4 |
| `POST /scenarios/actions/run` | supplier exists, 1 ≤ durationDays ≤ 365 | ANALYST+ | FR-05.1–05.3 |

Workflow order (FR-06.1): `FLAGGED → INVESTIGATING → CORRECTIVE_ACTION → EXECUTIVE_ESCALATION → RESOLVED`
(`CORRECTIVE_ACTION → RESOLVED` is also allowed: not every case needs executives.)

Roles (lowest → highest): `VIEWER < ANALYST < RISK_MANAGER < RISK_DIRECTOR`.

### Functions
- **Disruption simulation** (`api/services/simulation.py`) — see guide 13.
- **AI** (`api/services/ai.py`, Phase 4) — executive summary, supplier summary, mitigation
  recommendations, assistant chat.

---

## 6. Front end (Workshop) structure

```
web/src/
  main.jsx                 router setup
  App.jsx                  layout: top bar (user switcher), side navigation, <Outlet/>
  api/client.js            request() helper — adds X-User / X-Role headers
  api/*.js                 one file per area (dashboard, suppliers, parts, scenarios, escalations)
  auth/UserContext.jsx     current demo user (React Context)
  components/              shared widgets: KpiCard, RiskBadge, DataTable, FilterBar, Tabs, Modal …
  pages/                   one folder per screen (7)
```

Libraries: `react-router-dom` (navigation), `recharts` (charts), `cytoscape` (network graph).

---

## 7. Scope for the presentation

Build **all Must requirements**, then Should, then Could. If time is short, the order in
`docs/guide/` already follows priority. Phase 4 (AI) is all *Should/Could* and needs an API key —
it is the first thing to cut, and the demo is complete without it.

Out of scope (same as BRD §4.2): ERP replacement, automated PO placement, Tier 3+, onboarding,
real-time IoT, mobile.
