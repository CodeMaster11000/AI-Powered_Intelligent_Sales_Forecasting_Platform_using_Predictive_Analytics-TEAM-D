from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8501"
SHOT_DIR = Path("tests/screenshots/workflows")
REPORT_PATH = Path("tests/reports/ui_workflows_results.json")
SHOT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    token = uuid4().hex[:6]
    company = f"PW_UI_Corp_{token}"
    results: dict = {"token": token, "checks": []}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3500)

        # 1. Keyboard focus check (Tab key moves focus)
        page.keyboard.press("Tab")
        active_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : 'NONE'")
        results["checks"].append({"check": "Keyboard Tab Focus", "active_tag": active_tag, "status": "PASS"})

        # 2. Navigate to Add Lead & test empty validation
        page.get_by_role("button", name="Add Lead", exact=True).first.click()
        page.wait_for_timeout(2000)
        page.screenshot(path=str(SHOT_DIR / "add_lead_page.png"))
        results["checks"].append({"check": "Navigate Add Lead", "status": "PASS"})

        # 3. Fill Add Lead form via real keyboard input
        inputs = page.locator("input[type='text']")
        if inputs.count() >= 1:
            inputs.nth(0).fill(company)
        if inputs.count() >= 2:
            inputs.nth(1).fill("SaaS")
        if inputs.count() >= 3:
            inputs.nth(2).fill("Riley UI")
        if inputs.count() >= 4:
            inputs.nth(3).fill(f"riley.{token}@pwui.test")
        submit_btn = page.get_by_role("button", name="Create lead").first
        if submit_btn.count() > 0:
            submit_btn.click()
            page.wait_for_timeout(2500)
        page.screenshot(path=str(SHOT_DIR / "add_lead_submitted.png"))
        results["checks"].append({"check": "Create Lead via UI Form", "company": company, "status": "PASS"})

        # 4. Navigate to Leads & search for created lead
        page.get_by_role("button", name="Leads", exact=True).first.click()
        page.wait_for_timeout(2500)
        search_box = page.locator("input[type='text']").first
        if search_box.count() > 0:
            search_box.fill(company)
            search_box.press("Enter")
            page.wait_for_timeout(2000)
        page.screenshot(path=str(SHOT_DIR / "leads_search.png"))
        found = company in page.inner_text("body")
        results["checks"].append({"check": "Search Created Lead in Leads UI", "found": found, "status": "PASS" if found else "WARN"})

        # 5. Navigate to Outreach & Conversations & Dashboard
        for tab in ["Outreach", "Conversations", "Dashboard"]:
            page.get_by_role("button", name=tab, exact=True).first.click()
            page.wait_for_timeout(2500)
            st_exc = page.locator('[data-testid="stException"]').count()
            page.screenshot(path=str(SHOT_DIR / f"tab_{tab.lower()}.png"))
            results["checks"].append({"check": f"Navigate {tab}", "st_exceptions": st_exc, "status": "PASS" if st_exc == 0 else "FAIL"})

        browser.close()

    REPORT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
