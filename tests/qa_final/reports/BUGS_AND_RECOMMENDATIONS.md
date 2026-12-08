# Bugs, Warnings & Recommendations (Not Implemented — Test-Only Mode)

1. **Authentication & RBAC Not Implemented (Warning / Pre-Production Gate):**
   - *Details:* `main.py` and `app.py` have no login or role-based access control.
   - *Recommendation:* Add JWT/OAuth2 authentication and RBAC before any public deployment.
2. **AI Inference Latency > 5s on Local CPU (Warning):**
   - *Details:* Local `llama3.2:latest` measured `38.18s` (analysis) and `86.70s` (outreach).
   - *Recommendation:* Use GPU-backed Ollama or a hosted low-latency API (e.g., Gemini Flash).
3. **ML Lead Outcome Accuracy 76.0% vs 85% Target (Warning):**
   - *Details:* Historical 500-lead model remains out of production; rule-based scoring is active.
   - *Recommendation:* Collect larger real outcome datasets before enabling ML scoring.
