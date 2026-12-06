# SalesGenie AI — QA & Automated Testing Suite

This directory contains the independent, **test-only** QA suite for **SalesGenie AI**.
No existing application source files were modified.

## Structure
- `unit/` — Unit tests for scoring rubrics, validation schemas, and analytics edge cases
- `api/` — Backend API, DB constraint, CSV import, and error-handling tests
- `integration/` — End-to-end 6-module workflow tests (Workflows A–E)
- `e2e/` — Playwright browser automation tests against the live UI (`http://127.0.0.1:8501`)
- `responsive/` — Playwright multi-viewport responsive layout audit (12 viewports)
- `screenshots/` — Captured browser screenshots
- `reports/` — 8 comprehensive QA & audit reports

## Commands (Windows PowerShell)
```powershell
# Backend, API, Unit, Integration, Security & Performance tests
.\.venv\Scripts\python.exe -m pytest -c tests/pytest.ini tests/unit tests/api tests/integration

# Code coverage
.\.venv\Scripts\python.exe -m pytest -c tests/pytest.ini tests/unit tests/api tests/integration --cov=api --cov=db --cov-report=term-missing

# Playwright E2E & Responsive audit (requires live app on 127.0.0.1:8501)
.\.venv\Scripts\python.exe tests/e2e/run_e2e_browser_audit.py
.\.venv\Scripts\python.exe tests/responsive/run_responsive_audit.py
```
