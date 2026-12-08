# SalesGenie AI — Comprehensive Real-World QA & Remediation Report

**Execution Date:** 7 December 2026  
**Environment:** Windows 11 · Docker Compose (`postgres:16-alpine`, FastAPI `backend` on `:8001`, Streamlit `frontend` on `:8501`) · Python 3.13.5 · Pytest 8.4.2 · Playwright 1.65.3 (Chromium 159)

---

## 1. Architecture & Feature Inventory
- **Frontend:** Streamlit (`app.py`, `ui/pages/` — `dashboard.py`, `leads.py`, `outreach.py`, `conversations.py`, `ui/components.py`, `ui/styles.css`).
- **Backend:** FastAPI (`main.py`, `api/routes/` — `leads.py`, `outreach.py`, `conversations.py`, `crm.py`, `analytics.py`).
- **Database:** SQLAlchemy + Alembic (`0004_m4_sales_analytics (head)`) on SQLite (local) & PostgreSQL 16 (Docker).
- **AI & CRM:** Local Ollama (`llama3.2:latest`) for company analysis, outreach drafts, and transcript summaries; Salesforce & HubSpot CRM adapters.

---

## 2. Startup & Environment Verification
- `GET http://127.0.0.1:8001/health` → `{"status": "ok"}`
- `GET http://127.0.0.1:8501` → `HTTP 200`
- `salesgenie-postgres-1` → `Up (healthy)` on `127.0.0.1:5432`

---

## 3. Test Execution Summary

| Suite | Total | Passed | Failed | Notes |
|---|---:|---:|---:|---|
| **QA Pytest Suite** (`tests/unit`, `tests/api`, `tests/integration`) | 15 | 15 | 0 | 64% coverage (`api/scoring.py` 96%, `db/models.py` 100%) |
| **Existing Regression Suite** (`db/tests/test_milestone4.py`, `test_schema.py`, `test_analysis_provider.py`, `test_outreach_provider.py`) | 20 | 20 | 0 | Includes `test_end_to_end_six_module_integration` |
| **PostgreSQL 16 Parity** (`db/tests/test_postgres.py`) | 1 | 1 | 0 | Verified against Docker `postgres:16-alpine` |
| **Playwright E2E Tab Audit** (`tests/e2e/run_e2e_browser_audit.py`) | 6 | 6 | 0 | 0 console errors, 0 page errors |
| **Playwright Real-User UI Workflows** (`tests/e2e/run_full_ui_workflows.py`) | 7 | 6 | 0 | 1 `WARN` (search input timing/filter) |
| **Playwright 16-Viewport Responsive & A11y Audit** (`tests/responsive/run_full_16_viewport_audit.py`) | 16 | 16 | 0 | `0 px` horizontal overflow, `0` unlabeled buttons |

---

## 4. Viewport Matrix (16 / 16 Passed)
Tested across Desktop (`1920x1080`, `1600x900`, `1440x900`, `1366x768`, `1280x720`), Small Laptop (`1024x768`, `960x720`), Tablet (`820x1180`, `768x1024`, `1024x600`), and Mobile (`430x932`, `414x896`, `390x844`, `375x812`, `360x800`, `320x568`).  
All 16 viewports rendered with **`0 px` horizontal overflow**, **`0` Streamlit exceptions**, and **`0` unlabeled buttons**. Screenshots: `tests/screenshots/responsive_16/`.

---

## 5. Defects Remediated & Remaining Limitations
- **Remediated Earlier in Milestone 4:**
  - Fixed `StreamlitWidgetAlreadyInstantiatedError` on Dashboard lead jump (`app.py`, `ui/components.py`).
  - Fixed raw HTML rendering of `score_ring` (`ui/components.py`).
  - Fixed Docker port `8000` Windows exclusion conflict (`compose.yaml` → `127.0.0.1:8001:8000`).
- **Remaining Known Limitations:**
  - **Authentication / RBAC:** Not implemented (local-only development workspace).
  - **AI Latency `< 5s`:** Local CPU `llama3.2:latest` measured `38.18s` (analysis) and `86.70s` (outreach).
  - **ML Lead Outcome Model:** `76.0%` chronological holdout accuracy (below `85%` target; kept out of production).

---

## 6. Reproducible Test Commands
```powershell
.\.venv\Scripts\python.exe -m pytest -c tests/pytest.ini tests/unit tests/api tests/integration --cov=api --cov=db --cov-report=term-missing
.\.venv\Scripts\python.exe tests/e2e/run_full_ui_workflows.py
.\.venv\Scripts\python.exe tests/responsive/run_full_16_viewport_audit.py
```
