# SalesGenie AI — Performance & Reliability Test Report

**Execution Date:** 5 December 2026

## 1. Measured Application & UI Timings
| Operation | Measured Time | Environment |
|---|---:|---|
| **Streamlit Initial Page Load** | `4.75 s` | Docker `frontend` (`127.0.0.1:8501`) |
| **Tab Navigation (6 tabs)** | `2.61 s – 2.75 s` | Docker `frontend` |
| **End-to-End 6-Module API + DB Suite (mocked AI)** | `< 2.59 s` (15 tests total) | Isolated SQLite |
| **Dashboard Analytics Summary (`GET /api/v1/analytics/summary`)** | `< 2.00 s` | Isolated SQLite & Docker PostgreSQL |

## 2. Live AI Inference Timings (Local CPU `llama3.2:latest`)
- **Lead Company Analysis (`OllamaAnalysisProvider.analyze`):** `38.18 s` (Target: `< 5.00 s` — **Not Met on local CPU**)
- **Outreach Draft Generation (`OllamaOutreachProvider.generate`):** `86.70 s` (Target: `< 5.00 s` — **Not Met on local CPU**)
