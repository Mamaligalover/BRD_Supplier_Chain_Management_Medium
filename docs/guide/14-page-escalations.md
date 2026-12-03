# 14 — Page 6: Escalation & Corrective Action Board

## Goal
| Req | What | Priority |
|---|---|---|
| FR-06.1 | Kanban board, 5 columns by status | Must |
| FR-06.2 | Card: supplier, priority, owner, days open | Must |
| FR-06.3 | Advance status via governed action; Executive Escalation needs elevated role | Must |
| FR-06.4 | Create corrective action on a case | Must |
| FR-06.5 | Filters: owner, priority, supplier | Should |

## Foundry equivalent
Workshop board/kanban built on an Object Set grouped by `status`, with Actions on each card;
the case's linked `CorrectiveAction`s and its action log in a side panel.

## 14.1 Board
- One `useApi(getEscalations(filters))` → group cards by status **in the component** (derived data):
  ```js
  const STATUSES = ['FLAGGED','INVESTIGATING','CORRECTIVE_ACTION','EXECUTIVE_ESCALATION','RESOLVED']
  const byStatus = Object.groupBy(cases, c => c.status)      // C#: ToLookup(c => c.Status)
  ```
- CSS grid with 5 columns; column header shows the count.
- Card (FR-06.2): title, supplier name (link), `PriorityBadge`, owner, "12 days open" (red when
  > 30 and not resolved).
- Filters (FR-06.5) in the URL: owner, priority, supplier → passed to the API.

## 14.2 Moving a card (FR-06.3)
Use **buttons, not drag-and-drop**, on purpose: the card shows only the *allowed* next statuses
(same `NEXT` map as the API, copied to `web/src/domain/workflow.js`) → "Move to Investigating".
Why buttons? Every move is a governed action with a comment and permission check; drag-and-drop
invites "illegal" moves the API then has to reject. (Drag-and-drop is a Could-have; skip it.)
- Clicking opens a small modal with a **comment** (required) → `POST …/actions/advance`.
- "Executive Escalation" button visible only for RISK_DIRECTOR; for others show it disabled with a
  tooltip "Requires Risk Director" — this makes FR-06.3's elevated permission visible in the demo.
- On 409/403, show the API message in the modal.

## 14.3 Case side panel (FR-06.4)
Clicking a card opens a right-hand panel (or `?caseId=` in the URL):
- case properties + the originating risk event (link to the supplier profile's Risk Events tab)
- **Corrective actions** list + "Add corrective action" form (description, owner, due date)
- **Audit trail**: `GET /api/audit?objectId=EC-…` as a vertical timeline
  (`timestamp · user · action · before → after status`). This is the BRD's "full audit trail"
  made visible — one of the strongest demo moments.

## Checkpoint
- 8 seed cases distributed in the 5 columns; filter by owner works.
- As RISK_MANAGER: move a case FLAGGED → INVESTIGATING → CORRECTIVE_ACTION; try to resolve it with
  no corrective action → the 409 message appears; add one → resolve works.
- As RISK_MANAGER the Executive Escalation button is disabled; switch to RISK_DIRECTOR → it works.
- The audit timeline shows every step with the right user.
Commit: `"Page 6: Escalation & Corrective Action Board"`.
