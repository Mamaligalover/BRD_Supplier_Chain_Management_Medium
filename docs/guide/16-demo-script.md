# 16 — Presentation and demo script

## Before the demo (checklist)
- [ ] `git status` clean; tag the commit: `git tag demo-v1`
- [ ] Fresh run: `docker compose up -d` → `run_pipeline` → `seed_demo_cases` → API → web
- [ ] Write `README.md` in `ROOT`: what it is, architecture diagram (copy from ARCHITECTURE.md),
      how to run (the 5 commands), BRD requirement coverage table (FR id → done / partial / not)
- [ ] Browser zoom 110–125 %, close other tabs, start on `/dashboard`, user = RISK_MANAGER
- [ ] A backup: screenshots of every page in `docs/screenshots/` in case something breaks live
- [ ] Practice twice with a timer

## Story (10–12 minutes)

**1. The problem (1 min, no screen)** — BRD §2.2 in your own words: single-sourced AOG parts,
no Tier 2 visibility, reactive risk, email escalations.

**2. Architecture (2 min, one slide = the diagram)** — "I rebuilt the Foundry stack with open
tools so every layer is visible." Point at each box and say its Foundry name:
Data Connection → Pipeline Builder (Bronze/Silver/Gold) → Model Studio → Ontology → Actions &
Functions → Workshop.

**3. Executive Dashboard (1.5 min)** — 4 cards; heat grid ("risk concentrates in …");
top at-risk table: **SUP-007 has a ▲** — "still MEDIUM today, but the model projects HIGH within
30 days". Filter by region → everything updates.

**4. Network Explorer (1.5 min)** — the graph: click **SUP-031** — "a Tier 2 shared by 6 Tier 1
suppliers. A Tier 1-only view would never show this." Selection summary.

**5. Supplier Profile SUP-007 (2 min)** — risk chart with the dashed projection crossing 70;
financial health falling; Parts tab: 2 single-sourced AOG parts. **Flag a risk event** (live) →
**Open escalation** from it.

**6. Escalation Board (1.5 min)** — the new case is in FLAGGED. Advance it; show the
Executive Escalation button disabled for RISK_MANAGER; switch user to RISK_DIRECTOR → allowed.
Open the **audit trail**: every step, who, when, before/after.

**7. Simulator (1.5 min)** — run SUP-031 for 60 days, then a Tier 1 for 60 days, compare:
"the Tier 2 disruption is far worse — now we can plan before it happens."

**8. Parts (30 s)** — AOG-critical + single-source filter: the exposure list sourcing needs.

**9. Close (30 s)** — what maps 1:1 to Foundry, what's next (AI assistant / Phase 4, real
identity provider, incremental pipeline). Invite questions.

## Questions to prepare for
- *Why Neo4j?* Multi-tier questions are path questions; a graph answers them directly.
- *How is the risk score computed / can we trust it?* Show the formula; versioned `risk-v1`;
  in Foundry it would be a Model Studio model with drift monitoring.
- *How are permissions enforced?* In the API, not the UI; demo headers stand in for SSO.
- *What happens when the pipeline reruns?* MERGE → idempotent; cases/actions untouched.
- *How would this scale?* Incremental pipeline (`_ingested_at`), batched loader, indexes,
  Spark on a cluster — same code.
- *What's different in real Foundry?* Most wiring here (loader, API, auth, audit) is configuration
  there; the modelling decisions are the same.
