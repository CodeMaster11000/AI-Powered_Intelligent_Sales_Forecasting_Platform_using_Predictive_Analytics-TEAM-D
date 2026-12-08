# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **B2B Sales Representatives & Account Executives (inferred from SRS/UI):** Manage outbound prospects, review AI company intelligence, score lead readiness, draft personalized outreach emails/messages, summarize discovery calls, and sync updates to Salesforce/HubSpot.
- **Sales Managers / Revenue Ops (inferred from Dashboard & Analytics):** Track conversion rate, pipeline value, response times, sales cycle length, stage distribution, and prioritized follow-up recommendations.

## Product Purpose

SalesGenie AI is a local-first B2B Lead Intelligence, Outreach, Conversation Summarization, CRM Synchronization, and Sales Analytics workspace powered by FastAPI, Streamlit, PostgreSQL, LangGraph, and local Ollama (`llama3.2:latest`).

## Positioning

- Local, privacy-preserving AI intelligence (no hosted AI API key required; raw call transcripts are never retained—only structured summaries, key points, and action items persist).
- Transparent, explainable rule-based qualification & Sales-Readiness scoring (`Fit`, `Engagement`, `Intent`, `Decision Readiness` `0–25` each) alongside human-in-the-loop outreach drafts (SalesGenie never auto-sends emails or auto-creates CRM deals).

## Operating Context

- **Six Integrated Modules:**
  1. `Dashboard` — Live KPIs, pipeline overview with charts, follow-up recommendations, recent automation activity, and saved analytics snapshots.
  2. `Leads` — Directory search/filtering, status counts, lead edit, company analysis (`LangGraph` + `Ollama`), and saved insights.
  3. `Add Lead` — Single prospect creation with optional `estimated_value`.
  4. `Import CSV` — All-or-nothing validated bulk CSV import with template download.
  5. `Outreach` — Explainable readiness scoring, activity logging, and AI email/message composer with edit/download/Gmail/mailto export.
  6. `Conversations` — Transcript summarization, Salesforce/HubSpot CRM sync, sync audit logs, and activity timeline.
- **Deployment:** Local Docker Compose (`postgres`, `backend` on `127.0.0.1:8001`, `frontend` on `127.0.0.1:8501`) talking to host Ollama (`127.0.0.1:11434`).

## Capabilities and Constraints

- Authentication / RBAC is not enabled (`Local development workspace · Authentication is not enabled`).
- Scoring is an explainable heuristic estimate, not a calibrated ML conversion probability.
- CSV import is strictly atomic (all-or-nothing).
- Backend API contracts (`api/routes/*.py`, `api/schemas.py`) and UI tests (`ui/tests/test_lead_intelligence.py`) remain intact.

## Brand Commitments

- **Product Name:** SalesGenie AI (`SG` mark).
- **User-Pinned Visual Direction (5 Dec 2026):** Completely replace the legacy navy/slate UI with a `shadcn/ui`-style design system selected from `VoltAgent/awesome-design-md` (`vercel` / `v0` monochrome off-white `#fafafa`, `#ffffff` surfaces, `#e4e4e7` hairlines, `#171717`/`#18181b` ink & primary actions, crisp icons throughout, and chart-driven analytics dashboards).
