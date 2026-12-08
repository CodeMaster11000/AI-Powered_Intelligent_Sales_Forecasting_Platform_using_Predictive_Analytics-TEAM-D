from __future__ import annotations

import json
import time
from pathlib import Path
from uuid import uuid4

import requests
from playwright.sync_api import sync_playwright

API = "http://127.0.0.1:8001"
UI = "http://127.0.0.1:8501"
SHOT_PATH = Path("tests/screenshots/e2e/live_m1_to_m4_dashboard.png")
SHOT_PATH.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    token = uuid4().hex[:6]
    report: dict = {"token": token, "steps": []}

    # M1: Create Lead with estimated_value
    lead_payload = {
        "company_name": f"QA Audit Corp {token}",
        "industry": "SaaS",
        "contact_name": "Jordan QA",
        "email": f"jordan.{token}@qaaudit.test",
        "phone": "+1-555-0199",
        "estimated_value": 250000.0,
    }
    r = requests.post(f"{API}/api/v1/leads", json=lead_payload, timeout=10)
    assert r.status_code == 201, r.text
    lead = r.json()
    lead_id = lead["lead_id"]
    report["steps"].append({"milestone": "M1", "action": "Create Lead", "lead_id": lead_id, "status": "PASS"})

    # M1: Update Status to Proposal
    r = requests.patch(f"{API}/api/v1/leads/{lead_id}/status", json={"lead_status": "Proposal"}, timeout=10)
    assert r.status_code == 200, r.text
    report["steps"].append({"milestone": "M1", "action": "Update Status -> Proposal", "status": "PASS"})

    # M2: Score Lead & Log Activity
    r = requests.post(
        f"{API}/api/v1/leads/{lead_id}/activities",
        json={"activity_type": "call", "details": "QA discovery call"},
        timeout=10,
    )
    assert r.status_code == 201, r.text
    r = requests.post(f"{API}/api/v1/leads/{lead_id}/scores", timeout=10)
    assert r.status_code == 201, r.text
    score_data = r.json()
    report["steps"].append(
        {"milestone": "M2", "action": "Activity + Lead Score", "score": score_data["score"], "status": "PASS"}
    )

    # M3: CRM Mappings Check
    r = requests.get(f"{API}/api/v1/crm/mappings", timeout=10)
    assert r.status_code == 200, r.text
    report["steps"].append({"milestone": "M3", "action": "CRM Mappings Check", "status": "PASS"})

    # M4: Analytics Summary (verify pipeline_value >= 250,000) & Snapshot
    r = requests.get(f"{API}/api/v1/analytics/summary", params={"period": "all_time"}, timeout=10)
    assert r.status_code == 200, r.text
    summary = r.json()
    assert summary["kpis"]["pipeline_value"] >= 250000.0
    snap = requests.post(f"{API}/api/v1/analytics/refresh", params={"period": "all_time"}, timeout=10)
    assert snap.status_code == 201, snap.text
    report["steps"].append(
        {
            "milestone": "M4",
            "action": "Analytics Summary & Snapshot",
            "pipeline_value": summary["kpis"]["pipeline_value"],
            "total_leads": summary["kpis"]["total_leads"],
            "status": "PASS",
        }
    )

    # Playwright Live UI Verification on Dashboard
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(UI, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)
        page.screenshot(path=str(SHOT_PATH), full_page=False)
        body_text = page.inner_text("body")
        assert "$250K" in body_text or "$250,000" in body_text or "250" in body_text
        browser.close()
    report["steps"].append({"milestone": "M4-UI", "action": "Playwright Dashboard Check", "screenshot": str(SHOT_PATH), "status": "PASS"})

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
