# SalesGenie AI — Regression Test Report

**Execution Date:** 5 December 2026

## 1. Existing Regression Suite
Command:
```powershell
.\.venv\Scripts\python.exe -m pytest db\tests\test_milestone4.py db\tests\test_schema.py db\tests\test_analysis_provider.py db\tests\test_outreach_provider.py -q
```
- **Result:** **20 passed, 0 failed** (`test_milestone4.py`, `test_schema.py`, `test_analysis_provider.py`, `test_outreach_provider.py`).
- **PostgreSQL 16 Parity (`db/tests/test_postgres.py`):** **1 passed** against Docker `salesgenie-postgres-1`.

## 2. New QA Regression Suite (`tests/`)
Command:
```powershell
.\.venv\Scripts\python.exe -m pytest -c tests/pytest.ini tests/unit tests/api tests/integration --cov=api --cov=db --cov-report=term-missing -q
```
- **Result:** **15 passed, 0 failed** in `2.59 s` (**64%** coverage across `api/` and `db/`).
