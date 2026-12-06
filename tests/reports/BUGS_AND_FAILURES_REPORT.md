# SalesGenie AI — Bugs, Failures & Known Limitations Report

**Execution Date:** 5 December 2026

## 1. Automated Test Failures
- **0 failures** in the final 53-test execution (`15` QA Pytest + `20` Regression + `6` E2E + `12` Responsive).

## 2. Known Limitations & Non-Functional Gaps (Not Implemented / External)
1. **Authentication & RBAC (NOT IMPLEMENTED):**
   - **Affected Module:** Platform-wide (`main.py`, `app.py`).
   - **Behavior:** No login or role-based access control is implemented; `app.py` displays *"Local development workspace · Authentication is not enabled"*.
   - **Recommended Fix:** Add JWT/OAuth2 authentication and RBAC before any public deployment.
2. **AI Inference Latency `< 5s` Target (NOT MET ON LOCAL CPU):**
   - **Affected Module:** Module 2 (`api/analysis.py`) & Module 3 (`api/outreach.py`).
   - **Behavior:** Live `llama3.2:latest` on local CPU measured `38.18s` (analysis) and `86.70s` (outreach).
   - **Recommended Fix:** Use GPU-accelerated Ollama, a smaller quantized model, or a hosted low-latency inference API.
3. **ML Lead Outcome Accuracy (`76.0%` vs `85%` Target):**
   - **Affected Module:** Module 4 (`tools/train_lead_outcome_model.py`).
   - **Behavior:** Chronological holdout accuracy on 500 leads was `76.0%`; kept out of production.
   - **Recommended Fix:** Collect larger historical outcome datasets with richer behavioral features.
4. **Windows Sandbox `TestClient` Blocking:**
   - **Affected Tests:** `db/tests/test_api.py`, `db/tests/test_milestone3.py` (`anyio` socketpair blocks inside restricted Windows sandbox).
