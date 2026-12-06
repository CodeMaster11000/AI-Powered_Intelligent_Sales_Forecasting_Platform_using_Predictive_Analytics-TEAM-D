from __future__ import annotations

import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8501"
SCREENSHOT_DIR = Path("tests/screenshots/e2e")
REPORT_PATH = Path("tests/reports/e2e_results.json")
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

TABS = ["Dashboard", "Leads", "Add Lead", "Import CSV", "Outreach", "Conversations"]


def run_e2e_audit() -> None:
    results: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        console_errors: list[str] = []
        page_errors: list[str] = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        t0 = time.perf_counter()
        page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)
        initial_load_s = round(time.perf_counter() - t0, 2)

        for tab in TABS:
            t_tab = time.perf_counter()
            err_before = len(console_errors) + len(page_errors)
            try:
                btn = page.get_by_role("button", name=tab, exact=True).first
                if btn.count() > 0:
                    btn.click(timeout=10000)
                else:
                    page.get_by_text(tab, exact=True).first.click(timeout=10000)
                page.wait_for_timeout(2500)
                st_exceptions = page.locator('[data-testid="stException"]').count()
                screenshot_file = SCREENSHOT_DIR / f"tab_{tab.lower().replace(' ', '_')}.png"
                page.screenshot(path=str(screenshot_file), full_page=False)
                results.append(
                    {
                        "tab": tab,
                        "status": "FAIL" if st_exceptions > 0 else "PASS",
                        "st_exceptions": st_exceptions,
                        "new_errors": (len(console_errors) + len(page_errors)) - err_before,
                        "load_seconds": round(time.perf_counter() - t_tab, 2),
                        "screenshot": str(screenshot_file),
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "tab": tab,
                        "status": "FAIL",
                        "error": str(exc),
                        "load_seconds": round(time.perf_counter() - t_tab, 2),
                    }
                )

        browser.close()

    payload = {
        "base_url": BASE_URL,
        "initial_load_seconds": initial_load_s,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "tabs": results,
    }
    REPORT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    run_e2e_audit()
