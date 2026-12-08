from __future__ import annotations

import json
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8501"
SHOT_DIR = Path("tests/qa_final/screenshots/responsive")
REPORT_PATH = Path("tests/qa_final/reports/responsive_results.json")
SHOT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

VIEWPORTS = [
    ("mobile", 320, 568),
    ("mobile", 360, 640),
    ("mobile", 360, 800),
    ("mobile", 375, 812),
    ("mobile", 390, 844),
    ("mobile", 393, 852),
    ("mobile", 414, 896),
    ("mobile", 430, 932),
    ("mobile_landscape", 480, 854),
    ("tablet", 768, 1024),
    ("tablet", 820, 1180),
    ("small_laptop", 1024, 768),
    ("desktop", 1280, 720),
    ("desktop", 1366, 768),
    ("desktop", 1440, 900),
    ("desktop", 1920, 1080),
]


def main() -> None:
    results: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for category, w, h in VIEWPORTS:
            context = browser.new_context(viewport={"width": w, "height": h})
            page = context.new_page()
            try:
                page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(2500)
                m = page.evaluate(
                    """() => {
                        const doc = document.documentElement;
                        const btns = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
                        const unlabeled = btns.filter(b => !(b.innerText || b.getAttribute('aria-label') || '').trim()).length;
                        return {
                            overflowPx: Math.max(0, doc.scrollWidth - window.innerWidth),
                            stExceptions: document.querySelectorAll('[data-testid="stException"]').length,
                            headings: document.querySelectorAll('h1, h2, .sg-page-title').length,
                            visibleButtons: btns.length,
                            unlabeledButtons: unlabeled,
                        };
                    }"""
                )
                shot = SHOT_DIR / f"{category}_{w}x{h}.png"
                page.screenshot(path=str(shot), full_page=False)
                results.append(
                    {
                        "category": category,
                        "viewport": f"{w}x{h}",
                        "horizontal_overflow_px": m["overflowPx"],
                        "st_exceptions": m["stExceptions"],
                        "headings": m["headings"],
                        "visible_buttons": m["visibleButtons"],
                        "unlabeled_buttons": m["unlabeledButtons"],
                        "status": "PASS" if m["overflowPx"] <= 2 and m["stExceptions"] == 0 else "FAIL",
                        "screenshot": str(shot),
                    }
                )
            except Exception as exc:
                results.append({"category": category, "viewport": f"{w}x{h}", "status": "FAIL", "error": str(exc)})
            finally:
                context.close()
        browser.close()

    REPORT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
