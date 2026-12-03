# 15 — Page 7: AI Supply Risk Assistant (optional, Phase 4)

## Goal
| Req | What | Priority |
|---|---|---|
| FR-07.1 | Chat over Supplier, Part, Risk Event, Escalation data | Should |
| FR-07.2 | AI network risk summary (same as dashboard FR-01.6) | Should |
| FR-07.3 | Suggested actions | Could |
| FR-07.4 | Suggested follow-up questions | Could |
| FR-01.6 / FR-03.7 / FR-05.5 | AI summaries on dashboard, profile, simulator | Should |

Everything here is **Should/Could**. Build it only after pages 1–6 pass their checkpoints.
The demo is complete without it — if you skip it, keep the page with a "Phase 4" placeholder and
explain the design below in the presentation instead.

## Foundry equivalent
**AIP Logic** functions (summaries: fixed input → LLM → text) and **AIP Agent Studio** (an agent
that can call ontology tools to answer free-form questions).

## Design (we'll go through the details together when you get here)
- **Where the AI runs: only in the backend** (`api/services/ai.py`). The API key stays on the
  server (in `.env`), never in React. The browser calls `/api/ai/...` like any other endpoint.
- **Grounding**: the model never queries Neo4j directly. The backend collects the relevant ontology
  data (e.g. the dashboard summary + top 10 suppliers) as JSON and sends it with the prompt.
  The answer must only use that data. This is exactly what AIP Logic does with its object inputs.
- **Summaries (AIP Logic equivalent)**: three endpoints —
  `POST /api/ai/executive-summary`, `POST /api/ai/suppliers/{id}/summary`,
  `POST /api/ai/scenarios/{id}/mitigations`. Each: fetch data → prompt → text.
- **Assistant (Agent Studio equivalent)**: `POST /api/ai/chat` with the conversation. The model
  gets a few **tools** that map to your existing read endpoints (`search_suppliers`,
  `get_supplier`, `list_single_source_parts`, `list_open_escalations` …); the backend runs the
  tool the model asks for and sends back the result, until the model answers. Suggested actions
  (FR-07.3) = the model proposing e.g. "Open an escalation for SUP-007" rendered as a button that
  opens your existing action form — the **user** still clicks; the AI never executes actions
  (BRD §4.2: the app informs, it doesn't execute).
- **Model**: Anthropic Claude via the official `anthropic` Python SDK. We'll pick the model and
  write the tool-calling loop together at this step — the SDK and model names change often, so
  don't copy code for this from old tutorials.
- **Cost/safety**: cache summaries per input (same data → same summary, no new call); show
  "AI-generated, verify before acting" under every AI text.

## Checkpoint (when built)
- Executive summary mentions the real top-risk supplier and the trending one (SUP-007).
- Asking "Which AOG-critical parts have no alternate supplier?" returns the same parts as page 4.
- Without an API key the pages still load and show "AI not configured".
