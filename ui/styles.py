from __future__ import annotations

from pathlib import Path

_LIGHT_THEME_OVERRIDES = """
:root {
    color-scheme: light;
    --sg-canvas: #F4FBF4;
    --sg-surface-dim: #D4DCD5;
    --sg-surface-low: #EEF6EE;
    --sg-surface: #FFFFFF;
    --sg-surface-muted: #E8F0E9;
    --sg-surface-highest: #DDE4DD;
    --sg-hairline: #BBCABF;
    --sg-hairline-strong: #6C7A71;
    --sg-ink: #161D19;
    --sg-ink-heading: #161D19;
    --sg-ink-body: #161D19;
    --sg-ink-muted: #3C4A42;
    --sg-ink-subtle: #4A5A51;
    --sg-primary: #006C49;
    --sg-primary-hover: #00583B;
    --sg-on-primary: #FFFFFF;
    --sg-on-primary-muted: #D7F4E6;
    --sg-total-bg: #006C49;
    --sg-total-border: #006C49;
    --sg-total-ink: #FFFFFF;
    --sg-total-sub: #D7F4E6;
    --sg-link: #006C49;
    --sg-shadow-xs: 0 1px 3px rgba(14, 21, 17, 0.06);

    --sg-badge-green-bg: #DCFCE7;
    --sg-badge-green-ink: #006C49;
    --sg-badge-green-border: #86EFAC;
    --sg-badge-blue-bg: #E0F2FE;
    --sg-badge-blue-ink: #0369A1;
    --sg-badge-blue-border: #BAE6FD;
    --sg-badge-amber-bg: #FEF3C7;
    --sg-badge-amber-ink: #B45309;
    --sg-badge-amber-border: #FDE68A;
    --sg-badge-rose-bg: #FFE4E6;
    --sg-badge-rose-ink: #BA1A1A;
    --sg-badge-rose-border: #FECDD3;
    --sg-badge-indigo-bg: #EDE9FE;
    --sg-badge-indigo-ink: #5B21B6;
    --sg-badge-indigo-border: #DDD6FE;
    --sg-badge-zinc-bg: #E8F0E9;
    --sg-badge-zinc-ink: #3C4A42;
    --sg-badge-zinc-border: #BBCABF;
}

::selection {
    background: #006C49;
    color: #FFFFFF;
}

div[data-testid="stTextInputRootElement"]:focus-within,
div[data-testid="stTextAreaRootElement"]:focus-within,
div[data-testid="stSelectbox"] [role="group"]:focus-within,
div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="textarea"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: #006C49 !important;
    box-shadow: 0 0 0 2px rgba(0, 108, 73, 0.16) !important;
}
"""


def load_app_css(theme: str = "dark") -> str:
    """Return compiled SalesGenie AI Dark Intelligence CSS with optional light overrides."""
    css_path = Path(__file__).with_name("styles.css")
    base_css = css_path.read_text(encoding="utf-8")
    if theme == "light":
        return f"<style>\n{base_css}\n{_LIGHT_THEME_OVERRIDES}\n</style>"
    return f"<style>\n{base_css}\n</style>"
