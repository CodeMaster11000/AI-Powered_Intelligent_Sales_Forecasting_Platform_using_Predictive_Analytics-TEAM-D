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
    api_label = "API Connected" if api_online else "API Unreachable"
    pill_cls = "sg-sidebar-api-ok" if api_online else "sg-sidebar-api-err"
    shield_svg = (
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M12 2l7 3v6c0 5.25-3.4 9.74-7 11-3.6-1.26-7-5.75-7-11V5l7-3zm-1.1 12.6l5.3-5.3-1.4-1.4-3.9 3.88-1.9-1.9-1.4 1.42 3.3 3.3z"/>'
        "</svg>"
        if api_online
        else '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
    )

    with st.sidebar:
        st.markdown(
            """
            <div style="display:flex;align-items:center;gap:0.85rem;padding:0.2rem 0 1.05rem 0;border-bottom:1px solid var(--sg-hairline);margin-bottom:0.95rem;">
                <div style="width:3.1rem;height:3.1rem;border-radius:14px;background:linear-gradient(135deg,#10B981 0%,#059669 100%);display:grid;place-items:center;box-shadow:0 2px 6px rgba(16,185,129,0.28);flex-shrink:0;">
                    <svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M3 17l6-6 4 4 8-8"/>
                        <path d="M17 7h4v4"/>
                        <path d="M11 3l.75 1.6L13.4 5.3 11.75 6 11 7.6 10.25 6 8.6 5.3l1.65-.7L11 3z" fill="#FFFFFF" stroke="none"/>
                    </svg>
                </div>
                <div style="min-width:0;">
                    <div style="font-family:'Times New Roman',Times,Georgia,serif;font-size:1.42rem;font-weight:700;letter-spacing:-0.015em;line-height:1.12;color:var(--sg-ink);white-space:nowrap;">SalesGenie AI</div>
                    <div style="font-size:0.64rem;font-weight:600;letter-spacing:0.085em;text-transform:uppercase;color:var(--sg-ink-muted);margin-top:0.2rem;">REVENUE INTELLIGENCE</div>
                </div>
            </div>
            <div style="font-family:'Times New Roman',Times,Georgia,serif;font-size:0.8rem;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:var(--sg-ink-muted);margin:0.2rem 0 0.55rem 0.35rem;">MAIN</div>
            """,
            unsafe_allow_html=True,
        )
        for label, icon in _NAV_ITEMS[:4]:
            is_active = current_page == label
            if st.button(
                label,
                key=f"nav_{label}",
                icon=icon,
                type="secondary" if is_active else "tertiary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state["navigation"] = label
                    st.rerun()

        st.markdown(
            '<div style="border-top:1px solid var(--sg-hairline);margin:0.85rem 0 0.7rem 0;"></div>'
            '<div style="font-family:\'Times New Roman\',Times,Georgia,serif;font-size:0.8rem;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:var(--sg-ink-muted);margin:0 0 0.55rem 0.35rem;">AI FEATURES</div>',
            unsafe_allow_html=True,
        )
        for label, icon in _NAV_ITEMS[4:]:
            is_active = current_page == label
            if st.button(
                label,
                key=f"nav_{label}",
                icon=icon,
                type="secondary" if is_active else "tertiary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state["navigation"] = label
                    st.rerun()

        st.markdown(
            f"""
            <div style="border-top:1px solid var(--sg-hairline);margin:1.15rem 0 0.25rem 0;padding-top:0.95rem;">
                <div class="sg-sidebar-api-pill {pill_cls}">
                    {shield_svg}
                    <span>{api_label}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    bc_col, quick_add_col, theme_col, docs_col = st.columns([3.8, 0.85, 0.75, 0.85], gap="small")
    with bc_col:
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:0.5rem;padding:0.45rem 0;font-size:0.9rem;color:var(--sg-ink-muted);"><span>Dashboard</span><span>›</span><strong style="color:var(--sg-ink);font-weight:600;">{current_page}</strong></div>',
            unsafe_allow_html=True,
        )
    with quick_add_col:
        if st.button("Add Lead", key="top_add_lead", icon=":material/add:", type="primary", use_container_width=True):
            st.session_state["navigation"] = "Add Lead"
            st.rerun()
    with theme_col:
        next_theme = "dark" if theme == "light" else "light"
        toggle_label = "Dark" if theme == "light" else "Light"
        toggle_icon = ":material/dark_mode:" if theme == "light" else ":material/light_mode:"
        if st.button(toggle_label, key="theme_toggle", icon=toggle_icon, type="secondary", use_container_width=True):
            st.session_state["ui_theme"] = next_theme
            st.query_params["theme"] = next_theme
            st.rerun()
    with docs_col:
        st.link_button("API Docs", f"{API_DOCS_URL}/docs", icon=":material/open_in_new:", use_container_width=True)

    st.markdown('<div class="sg-navbar-sep"></div>', unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title="SalesGenie AI",
        page_icon=":material/analytics:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    if "ui_theme" not in st.session_state:
        qp_theme = st.query_params.get("theme", "light")
        st.session_state["ui_theme"] = "dark" if qp_theme == "dark" else "light"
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
