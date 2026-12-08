from __future__ import annotations

from pathlib import Path

_DARK_THEME_OVERRIDES = """
:root {
    color-scheme: dark;
    --sg-canvas: #0E1511;
    --sg-surface-dim: #09100C;
    --sg-surface-low: #161D19;
    --sg-surface: #1A211D;
    --sg-surface-muted: #242C27;
    --sg-surface-highest: #2F3632;
    --sg-hairline: #3C4A42;
    --sg-hairline-strong: #6C7A71;
    --sg-ink: #EBF3EB;
    --sg-ink-heading: #EBF3EB;
    --sg-ink-body: #DDE4DD;
    --sg-ink-muted: #C1C8C2;
    --sg-ink-subtle: #A7B8AE;
    --sg-primary: #4EDEA3;
    --sg-primary-hover: #34D399;
    --sg-on-primary: #003824;
    --sg-on-primary-muted: #BAEED1;
    --sg-total-bg: rgba(16, 185, 129, 0.14);
    --sg-total-border: rgba(78, 222, 163, 0.45);
    --sg-total-ink: #EBF3EB;
    --sg-total-sub: #4EDEA3;
    --sg-link: #4EDEA3;
    --sg-shadow-xs: 0 2px 8px rgba(0, 0, 0, 0.35);

    --sg-badge-green-bg: rgba(16, 185, 129, 0.16);
    --sg-badge-green-ink: #4EDEA3;
    --sg-badge-green-border: rgba(78, 222, 163, 0.38);
    --sg-badge-blue-bg: rgba(56, 189, 248, 0.16);
    --sg-badge-blue-ink: #38BDF8;
    --sg-badge-blue-border: rgba(56, 189, 248, 0.38);
    --sg-badge-amber-bg: rgba(251, 191, 36, 0.16);
    --sg-badge-amber-ink: #FBBF24;
    --sg-badge-amber-border: rgba(251, 191, 36, 0.38);
    --sg-badge-rose-bg: rgba(251, 113, 133, 0.16);
    --sg-badge-rose-ink: #FB7185;
    --sg-badge-rose-border: rgba(251, 113, 133, 0.38);
    --sg-badge-indigo-bg: rgba(167, 139, 250, 0.16);
    --sg-badge-indigo-ink: #A78BFA;
    --sg-badge-indigo-border: rgba(167, 139, 250, 0.38);
    --sg-badge-zinc-bg: #242C27;
    --sg-badge-zinc-ink: #DDE4DD;
    --sg-badge-zinc-border: #3C4A42;
}
"""


def load_app_css(theme: str = "light") -> str:
    """Return compiled SalesGenie AI Premium Light CSS with optional dark theme overrides."""
    css_path = Path(__file__).with_name("styles.css")
    base_css = css_path.read_text(encoding="utf-8")
    if theme == "dark":
        return f"<style>\n{base_css}\n{_DARK_THEME_OVERRIDES}\n</style>"
    return f"<style>\n{base_css}\n</style>"
