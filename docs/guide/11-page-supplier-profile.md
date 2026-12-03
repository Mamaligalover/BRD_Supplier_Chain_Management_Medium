# 11 — Page 3: Supplier Profile

## Goal
| Req | What | Priority |
|---|---|---|
| FR-03.1 | Property list (name, tier, region, category, qualification status…) | Must |
| FR-03.2 | Risk score history chart (model output) | Must |
| FR-03.3 | Financial health history chart | Should |
| FR-03.4 | Parts this supplier is qualified for | Must |
| FR-03.5 | Risk events table | Must |
| FR-03.6 | Tier 2 sub-suppliers (when Tier 1) | Should |
| FR-03.7 | AI supplier summary | Should → step 15 |
| FR-03.8 | Action: flag a new risk event | Must |
| FR-03.9 | Action: open escalation from a risk event | Must |
| FR-03.10 | Launch a simulation for this supplier | Should |
| FR-03.11 | Tabs: Overview · Parts · Risk Events · Purchase Orders | Must |

## Foundry equivalent
A Workshop **Object View** for `Supplier`: header, property list, linked object tables in tabs,
time-series charts, and **Action buttons** that open action forms.

## 11.1 Page structure
`/suppliers/:supplierId` → `SupplierProfilePage`
```
Header: name · RiskBadge · score (big) · trend arrow · [Flag risk event] [Simulate disruption]
Tabs:   Overview | Parts | Risk Events | Purchase Orders
```
- Load the supplier with `useApi(() => getSupplier(id), [id])`. 404 → friendly "Supplier not found".
- Active tab in the URL too (`?tab=parts`) — same reason as the dashboard filters.
- Each tab is a component that loads **its own** data only when shown (lazy) — the Overview
  doesn't need the 30 purchase orders.

## 11.2 Overview tab
- **Property list** (FR-03.1): `<dl>` grid like the course's `SupplierDetail`.
- **Risk score chart** (FR-03.2): `LineChart` of `riskScore` by month, `ReferenceLine y={70}`,
  plus a dashed point for `projectedRiskScore30d` one month after the last (add it as an extra
  data row with only `projected` set, and a second `<Line dataKey="projected" strokeDasharray="4 4" />`).
  Show "Model: risk-v1" under the chart (governance).
- **Financial health chart** (FR-03.3): same data, `financialHealth` (+ `onTimeRate × 100` as a
  second line if you like).
- **Sub-suppliers** (FR-03.6): if `tier === 1`, a small table of `subSuppliers` with risk badges and
  a "shared by N Tier 1s" column; each row links to that supplier's profile.

## 11.3 Parts / Risk Events / Purchase Orders tabs
`DataTable`s on the corresponding endpoints.
- Parts: criticality badge, single-source flag (⚠ when true), lead time, unit cost, primary? — row
  click → `/parts?partId=...` (page 4 can pre-select it).
- Risk Events: newest first, severity badge, source (FEED/USER), and an **"Open escalation"** button
  on rows where `hasOpenCase` is false (FR-03.9).
- Purchase Orders: date, part, qty, amount, status, shipment status / days late.

## 11.4 Action forms (FR-03.8, FR-03.9) — the pattern for every action in the app
`components/ActionForm` pattern inside a `Modal`:
1. controlled inputs (Lesson 9) for each field; client-side checks for obvious errors
2. Submit → `setBusy(true)` → call the API action → on success: close modal, show a short
   success message ("Risk event RE-0083 flagged"), and **reload** the affected data
   (`reload()` from `useApi`) → on error: show `err.message` inside the modal (409/403 text from
   the API) and keep the form open
3. Buttons hidden when `!hasRole(user, 'ANALYST')` (flag) / `'RISK_MANAGER'` (open escalation)

**Flag risk event** fields: type (select), severity (select), description (textarea, ≥ 10 chars).
**Open escalation** fields: title (prefilled from the event), priority (P1/P2/P3), owner (prefilled
with current user).
After opening a case, offer a link "View on Escalation Board" → `/escalations?caseId=…`.

## 11.5 Simulate button (FR-03.10)
`navigate('/simulator?supplierId=' + id)` — the simulator reads it and pre-fills the form
("without re-entering supplier context").

## Checkpoint
- `/suppliers/SUP-007`: chart rises over 6 months, dashed projection crosses the 70 line.
- Flag a HIGH risk event as ANALYST → appears in Risk Events immediately; as VIEWER the button
  is hidden.
- Open an escalation from it → the row's button disappears (`hasOpenCase`); trying again via
  Swagger → 409.
- Tabs keep their state in the URL; browser back returns to the previous tab.
Commit: `"Page 3: Supplier Profile with actions"`.
