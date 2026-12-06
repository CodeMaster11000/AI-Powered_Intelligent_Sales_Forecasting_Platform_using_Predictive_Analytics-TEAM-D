from __future__ import annotations

import json
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8501"
SCREENSHOT_DIR = Path("tests/screenshots/responsive")
REPORT_PATH = Path("tests/reports/responsive_results.json")
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

VIEWPORTS = [
    ("desktop", 1920, 1080),
    ("desktop", 1440, 900),
    ("desktop", 1366, 768),
    ("laptop", 1280, 800),
    ("laptop", 1024, 768),
    ("tablet", 768, 1024),
    ("tablet", 820, 1180),
    ("mobile", 430, 932),
    ("mobile", 390, 844),
    ("mobile", 375, 812),
    ("mobile", 360, 800),
    ("mobile", 320, 720),
]


def run_responsive_audit() -> None:
    results: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for category, width, height in VIEWPORTS:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            try:
                page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(3000)
                metrics = page.evaluate(
                    """() => {
                        const doc = document.documentElement;
                        return {
                            scrollWidth: doc.scrollWidth,
                            innerWidth: window.innerWidth,
                            horizontalOverflowPx: Math.max(0, doc.scrollWidth - window.innerWidth),
                            stExceptions: document.querySelectorAll('[data-testid="stException"]').length,
                        };
                    }"""
                )
                shot = SCREENSHOT_DIR / f"{category}_{width}x{height}.png"
                page.screenshot(path=str(shot), full_page=False)
                overflow = metrics["horizontalOverflowPx"]
                results.append(
                    {
                        "category": category,
                        "viewport": f"{width}x{height}",
                        "horizontal_overflow_px": overflow,
                        "st_exceptions": metrics["stExceptions"],
                        "status": "PASS" if overflow <= 2 and metrics["stExceptions"] == 0 else "FAIL",
                        "screenshot": str(shot),
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "category": category,
                        "viewport": f"{width}x{height}",
                        "status": "FAIL",
                        "error": str(exc),
                    }
                )
            finally:
                context.close()
        browser.close()

    REPORT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    run_responsive_audit()
