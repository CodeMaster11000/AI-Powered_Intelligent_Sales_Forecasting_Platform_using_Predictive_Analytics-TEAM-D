from __future__ import annotations

import streamlit as st

from ui.client import API_DOCS_URL, ApiRequestError, api_request
from ui.pages.conversations import render_conversations
from ui.pages.dashboard import render_dashboard
from ui.pages.leads import render_add_lead, render_import, render_leads
from ui.pages.outreach import render_outreach
from ui.styles import load_app_css

_NAV_ITEMS: list[tuple[str, str]] = [
    ("Dashboard", ":material/space_dashboard:"),
    ("Leads", ":material/groups:"),
    ("Add Lead", ":material/person_add:"),
    ("Import CSV", ":material/upload_file:"),
    ("Outreach", ":material/send:"),
    ("Conversations", ":material/forum:"),
]


def _check_api_online() -> bool:
    try:
        api_request("GET", "/health")
        return True
    except ApiRequestError:
        return False


def _render_top_navbar(current_page: str, theme: str, api_online: bool) -> None:
    dot_cls = "sg-api-dot" if api_online else "sg-api-dot sg-api-dot-off"
    api_label = "API connected" if api_online else "API unreachable"
    state_cls = "sg-state-success" if api_online else "sg-state-error"

    top_left, top_theme, top_docs = st.columns([4.2, 0.95, 0.95], gap="small")
    with top_left:
        st.markdown(
            f"""
            <div class="sg-topbar-brand">
                <div class="sg-topbar-identity" style="gap:0.85rem;align-items:center;">
                    <div style="width:3.1rem;height:3.1rem;border-radius:14px;background:linear-gradient(135deg,#10b981 0%,#34d399 50%,#38bdf8 100%);display:grid;place-items:center;box-shadow:0 4px 18px rgba(16,185,129,0.35);flex-shrink:0;">
                        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#002b1c" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">
                            <path d="M3 17l6-6 4 4 8-8"/>
                            <path d="M17 7h4v4"/>
                            <path d="M12 3l1 2.2L15.2 6 13 6.8 12 9l-1-2.2L8.8 6 11 5.2 12 3z" fill="#002b1c" stroke="none"/>
                        </svg>
                    </div>
                    <div>
                        <div class="sg-sidebar-title" style="font-size:1.55rem;font-weight:800;letter-spacing:-0.02em;line-height:1.15;">SalesGenie AI</div>
                        <div class="sg-sidebar-sub" style="font-size:0.85rem;font-weight:600;letter-spacing:0.04em;text-transform:uppercase;color:#4EDEA3;">Revenue Intelligence</div>
                    </div>
                </div>
                <span class="sg-state-badge {state_cls}">
                    <span class="{dot_cls}"></span>
                    <span>{api_label}</span>
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with top_theme:
        next_theme = "dark" if theme == "light" else "light"
        toggle_label = "Dark" if theme == "light" else "Light"
        toggle_icon = ":material/dark_mode:" if theme == "light" else ":material/light_mode:"
        if st.button(
            toggle_label,
            key="theme_toggle",
            icon=toggle_icon,
            type="secondary",
            use_container_width=True,
        ):
            st.session_state["ui_theme"] = next_theme
            st.query_params["theme"] = next_theme
            st.rerun()
    with top_docs:
        st.link_button(
            "API Docs",
            f"{API_DOCS_URL}/docs",
            icon=":material/open_in_new:",
            use_container_width=True,
        )

    nav_cols = st.columns([1.08, 0.85, 1.0, 1.1, 0.98, 1.3], gap="small")
    for col, (label, icon) in zip(nav_cols, _NAV_ITEMS):
        is_active = current_page == label
        if col.button(
            label,
            key=f"nav_{label}",
            icon=icon,
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            if not is_active:
                st.session_state["navigation"] = label
                st.rerun()

    st.markdown('<div class="sg-navbar-sep"></div>', unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title="SalesGenie AI",
        page_icon=":material/analytics:",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    if "ui_theme" not in st.session_state:
        qp_theme = st.query_params.get("theme", "dark")
        st.session_state["ui_theme"] = "light" if qp_theme == "light" else "dark"
    theme = st.session_state["ui_theme"]
    st.markdown(load_app_css(theme), unsafe_allow_html=True)

    if "_pending_navigation" in st.session_state:
        st.session_state["navigation"] = st.session_state.pop("_pending_navigation")
    if "navigation" not in st.session_state:
        st.session_state["navigation"] = "Dashboard"

    current_page = st.session_state["navigation"]
    api_online = _check_api_online()
    _render_top_navbar(current_page, theme, api_online)

    if current_page == "Dashboard":
        render_dashboard()
    elif current_page == "Leads":
        render_leads()
    elif current_page == "Add Lead":
        render_add_lead()
    elif current_page == "Import CSV":
        render_import()
    elif current_page == "Outreach":
        render_outreach()
    else:
        render_conversations()


if __name__ == "__main__":
    main()
