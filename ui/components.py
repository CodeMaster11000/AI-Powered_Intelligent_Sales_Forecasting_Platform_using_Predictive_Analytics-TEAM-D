from __future__ import annotations

import html
from datetime import datetime, timezone

import streamlit as st

from ui.client import ApiRequestError, api_request, show_api_error

_SVG_PATHS: dict[str, str] = {
    "dashboard": '<rect x="3" y="3" width="7" height="9" rx="1" /><rect x="14" y="3" width="7" height="5" rx="1" /><rect x="14" y="12" width="7" height="9" rx="1" /><rect x="3" y="16" width="7" height="5" rx="1" />',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />',
    "user-plus": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><line x1="19" y1="8" x2="19" y2="14" /><line x1="22" y1="11" x2="16" y2="11" />',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" />',
    "send": '<line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />',
    "trend": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17" /><polyline points="16 7 22 7 22 13" />',
    "dollar": '<line x1="12" y1="1" x2="12" y2="23" /><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />',
    "briefcase": '<rect x="2" y="7" width="20" height="14" rx="2" /><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2" />',
    "clock": '<circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2" /><line x1="16" y1="2" x2="16" y2="6" /><line x1="8" y1="2" x2="8" y2="6" /><line x1="3" y1="10" x2="21" y2="10" />',
    "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" /><circle cx="12" cy="7" r="4" />',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2" /><polyline points="22,6 12,13 2,6" />',
    "pin": '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" /><circle cx="12" cy="10" r="3" />',
    "building": '<rect x="4" y="2" width="16" height="20" rx="2" /><path d="M9 22v-4h6v4" /><line x1="8" y1="6" x2="8" y2="6.01" /><line x1="16" y1="6" x2="16" y2="6.01" /><line x1="12" y1="6" x2="12" y2="6.01" /><line x1="8" y1="10" x2="8" y2="10.01" /><line x1="16" y1="10" x2="16" y2="10.01" /><line x1="12" y1="10" x2="12" y2="10.01" /><line x1="8" y1="14" x2="8" y2="14.01" /><line x1="16" y1="14" x2="16" y2="14.01" /><line x1="12" y1="14" x2="12" y2="14.01" />',
    "target": '<circle cx="12" cy="12" r="10" /><circle cx="12" cy="12" r="6" /><circle cx="12" cy="12" r="2" />',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z" />',
    "note": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><polyline points="14 2 14 8 20 8" /><line x1="16" y1="13" x2="8" y2="13" /><line x1="16" y1="17" x2="8" y2="17" />',
    "chat": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />',
    "sparkles": '<path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.9L12 3z" />',
    "alert": '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />',
    "channel": '<polyline points="17 1 21 5 17 9" /><path d="M3 11V9a4 4 0 0 1 4-4h14" /><polyline points="7 23 3 19 7 15" /><path d="M21 13v2a4 4 0 0 1-4 4H3" />',
    "bar-chart": '<line x1="12" y1="20" x2="12" y2="10" /><line x1="18" y1="20" x2="18" y2="4" /><line x1="6" y1="20" x2="6" y2="16" />',
    "pie-chart": '<path d="M21.21 15.89A10 10 0 1 1 8 2.83" /><path d="M22 12A10 10 0 0 0 12 2v10z" />',
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />',
    "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />',
}


def _svg_icon(name: str, size: int = 16) -> str:
    body = _SVG_PATHS.get(name, _SVG_PATHS["note"])
    return (
        f'<svg aria-hidden="true" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;">'
        f'{body}</svg>'
    )


def render_page_header(
    scope_label: str,
    title: str,
    description: str,
    *,
    icon_name: str = "dashboard",
    hero: bool = False,
) -> None:
    hdr_cls = "sg-page-header sg-page-header-hero" if hero else "sg-page-header"
    st.markdown(
        f"""
        <header class="{hdr_cls}">
            <div class="sg-page-header-left">
                <div class="sg-page-icon-box">{_svg_icon(icon_name, 25)}</div>
                <div class="sg-page-header-text">
                    <h1>{html.escape(title)}</h1>
                    <p>{html.escape(description)}</p>
                </div>
            </div>
            <span class="sg-page-scope">{_svg_icon("bar-chart", 14)}<span>{html.escape(scope_label)}</span></span>
        </header>
        """,
        unsafe_allow_html=True,
    )


def crm_status_badge(status: str) -> str:
    badges = {
        "succeeded": ("Synced", "success"),
        "failed": ("Failed", "error"),
        "partial": ("Partially synced", "warning"),
        "not_requested": ("Not requested", "neutral"),
        "configured": ("Ready", "success"),
        "not_configured": ("Not configured", "neutral"),
    }
    label, tone = badges.get(status, ("Unknown", "neutral"))
    return (
        f'<span class="sg-state-badge sg-state-{tone}">'
        f'<span class="sg-state-dot"></span>{label}</span>'
    )


def crm_entity_label(provider: str, entity_type: str) -> str:
    if entity_type == "contact":
        return "Lead" if provider == "salesforce" else "Contact"
    if entity_type == "deal_stage":
        return "Opportunity stage" if provider == "salesforce" else "Deal stage"
    return "Activity"


def render_crm_sync_record(
    *,
    provider: str,
    entity_type: str,
    status: str,
    external_id: str | None,
    error_code: str | None,
    created_at: str | None = None,
) -> None:
    provider_label = "Salesforce" if provider == "salesforce" else "HubSpot"
    entity_label = crm_entity_label(provider, entity_type)
    badge_html = crm_status_badge(status)
    ts_html = (
        html.escape(created_at[:19].replace("T", " ") + " UTC")
        if created_at
        else "Just now"
    )
    if external_id:
        action_desc = f"{entity_label} record synchronized in {provider_label}."
        id_html = (
            f'<span class="sg-tag-pill" style="font-family:monospace;">'
            f'ID: {html.escape(external_id)}</span>'
        )
    else:
        action_desc = f"No {entity_label.lower()} record created in {provider_label}."
        id_html = '<span class="sg-score-note">No external ID</span>'

    err_html = ""
    if error_code:
        err_msg = (
            "Access token expired — refresh token in .env"
            if error_code == "CRM_AUTH_FAILED"
            else html.escape(error_code)
        )
        err_html = (
            f'<div class="sg-err-banner" style="display:flex;align-items:center;gap:0.4rem;">'
            f'{_svg_icon("alert", 14)}<span><strong>{html.escape(error_code)}</strong> · {err_msg}</span></div>'
        )

    card_html = (
        f'<div class="sg-card sg-card-compact">'
        f'<div class="sg-card-row">'
        f'<strong class="sg-card-title">{provider_label} · {entity_label}</strong>'
        f'{badge_html}'
        f'</div>'
        f'<div class="sg-card-desc">{action_desc}</div>'
        f'<div class="sg-card-row" style="margin-top:0.45rem;">'
        f'{id_html}'
        f'<span class="sg-score-note">{ts_html}</span>'
        f'</div>'
        f'{err_html}'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def clear_lead_filters() -> None:
    st.session_state["lead_query"] = ""
    st.session_state["lead_status_filter"] = "All statuses"
    st.session_state["lead_industry_filter"] = "All industries"
    st.session_state["lead_directory_page"] = 1


def select_dashboard_lead(lead_id: int) -> None:
    st.session_state["selected_lead_id"] = lead_id


def _split_insight_item(text: str) -> tuple[str | None, str]:
    if ":" in text:
        head, body = text.split(":", 1)
        if 2 <= len(head.strip()) <= 60 and body.strip():
            return head.strip(), body.strip()
    return None, text.strip()


def _render_insight_cards_html(items: list[str], empty_msg: str, variant: str) -> str:
    if not items:
        return (
            f'<div class="sg-intel-card sg-intel-empty">'
            f'<div class="sg-intel-desc">{html.escape(empty_msg)}</div>'
            f'</div>'
        )
    tag_label = "Need" if variant == "need" else "Opportunity"
    icon_name = "target" if variant == "need" else "sparkles"
    cards = []
    for raw in items:
        title, desc = _split_insight_item(str(raw))
        title_html = (
            f'<div class="sg-intel-title">{html.escape(title)}</div>'
            if title
            else ""
        )
        cards.append(
            f'<div class="sg-intel-card sg-intel-{variant}">'
            f'<span class="sg-intel-tag">{_svg_icon(icon_name, 12)}{tag_label}</span>'
            f'{title_html}'
            f'<div class="sg-intel-desc">{html.escape(desc)}</div>'
            f'</div>'
        )
    return "".join(cards)


def render_saved_analysis(lead_id: int) -> None:
    saved = st.session_state.get(f"analysis-{lead_id}")
    if saved is None:
        try:
            saved = api_request("GET", f"/api/v1/leads/{lead_id}/analysis")
        except ApiRequestError as error:
            if error.code == "ANALYSIS_NOT_FOUND":
                st.info("No saved company analysis yet.")
                return
            show_api_error(error)
            return

    if saved.get("lead_id") != lead_id:
        st.error("The saved analysis does not belong to the selected lead.")
        return
    qualification = saved.get("qualification")
    if not isinstance(qualification, dict):
        st.error("The saved analysis has an invalid qualification result.")
        return
    score = qualification.get("score")
    if score is not None and (
        not isinstance(score, int) or isinstance(score, bool) or not 0 <= score <= 100
    ):
        st.error("The saved analysis has an invalid qualification score.")
        return

    if score is None:
        ring_color = "var(--sg-ink-subtle)"
        grade_label = "Insufficient evidence"
        score_ring = (
            '<div class="sg-score-ring-wrap">'
            '<div class="sg-score-value" style="color:var(--sg-ink-subtle)">—</div>'
            "</div>"
        )
        score_sub = "Estimate unavailable"
        score_note = "Not enough evidence for a qualification estimate."
    else:
        ring_color = (
            "var(--sg-badge-green-ink)"
            if score >= 75
            else "var(--sg-badge-amber-ink)"
            if score >= 45
            else "var(--sg-ink-muted)"
        )
        grade_label = (
            "High Readiness"
            if score >= 75
            else "Moderate Readiness"
            if score >= 45
            else "Needs Discovery"
        )
        circumference = 213.6
        dash_offset = circumference * (1 - score / 100.0)
        score_ring = (
            '<div class="sg-score-ring-wrap">'
            '<svg class="sg-score-ring" viewBox="0 0 84 84">'
            '<circle class="sg-ring-bg" cx="42" cy="42" r="34" />'
            f'<circle class="sg-ring-fg" cx="42" cy="42" r="34" stroke="{ring_color}" '
            f'stroke-dasharray="{circumference}" stroke-dashoffset="{dash_offset:.1f}" />'
            '</svg>'
            f'<div class="sg-score-value" style="color:{ring_color}">{score}</div>'
            '</div>'
        )
        score_sub = f"{grade_label} · {score}/100"
        score_note = "Estimate only; not a predicted conversion probability."

    summary_html = html.escape(str(saved.get("summary", "")))
    rationale_raw = str(qualification.get("rationale", ""))

    signals: list[str] = []
    prose_notes: list[str] = []
    if "|" in rationale_raw:
        raw_parts = [p.strip() for p in rationale_raw.split("|") if p.strip()]
        for idx, part in enumerate(raw_parts):
            if idx == 0 and "Signals:" in part:
                prefix, first_sig = part.split("Signals:", 1)
                if prefix.strip():
                    prose_notes.append(prefix.strip().rstrip("."))
                if first_sig.strip():
                    signals.append(first_sig.strip())
            elif idx == len(raw_parts) - 1 and "Domain Assessment:" in part:
                last_sig, domain_note = part.split("Domain Assessment:", 1)
                if last_sig.strip():
                    signals.append(last_sig.strip().rstrip("."))
                if domain_note.strip():
                    prose_notes.append("Domain Assessment: " + domain_note.strip())
            else:
                signals.append(part)
    else:
        prose_notes.append(rationale_raw)

    chips_html = (
        '<div class="sg-signal-chips">'
        + "".join(
            f'<span class="sg-signal-chip sg-signal-chip-{idx % 4}">{html.escape(s)}</span>'
            for idx, s in enumerate(signals)
        )
        + "</div>"
        if signals
        else ""
    )
    prose_html = (
        '<div class="sg-intel-rationale">'
        + "<br>".join(html.escape(n) for n in prose_notes)
        + "</div>"
        if prose_notes
        else ""
    )

    needs_html = _render_insight_cards_html(
        saved.get("potential_needs") or [],
        "No needs were identified.",
        "need",
    )
    opps_html = _render_insight_cards_html(
        saved.get("opportunities") or [],
        "No opportunities were identified.",
        "opp",
    )

    st.markdown(
        f"""
        <div class="sg-intel-header">
            <span class="sg-intel-heading">{_svg_icon("bar-chart", 16)}Lead Intelligence</span>
            <span class="sg-ai-badge">AI Generated · Unverified</span>
        </div>
        <div class="sg-intel-summary">
            <span style="color:var(--sg-badge-amber-ink);flex-shrink:0;margin-top:2px;">{_svg_icon("sparkles", 17)}</span>
            <span>{summary_html}</span>
        </div>
        <div class="sg-score-panel">
            <div class="sg-score-top">
                {score_ring}
                <div class="sg-score-meta">
                    <div class="sg-score-label">Qualification Score</div>
                    <div class="sg-score-sub" style="color:{ring_color}">{score_sub}</div>
                    <div class="sg-score-note">{score_note} Verify generated information before use.</div>
                </div>
            </div>
            <div class="sg-score-details">
                <div class="sg-score-details-title">Qualification Signals</div>
                {chips_html}
                {prose_html}
            </div>
        </div>
        <div class="sg-intel-grid">
            <div>
                <div class="sg-col-heading">Potential needs</div>
                {needs_html}
            </div>
            <div>
                <div class="sg-col-heading">Opportunities</div>
                {opps_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def set_navigation(page: str) -> None:
    st.session_state["_pending_navigation"] = page


def _format_currency_compact(amount: float) -> str:
    if amount >= 1_000_000:
        return f"${amount / 1_000_000:.2f}M"
    if amount >= 1_000:
        return f"${amount / 1_000:.1f}K"
    return f"${amount:,.0f}"


def _format_relative_time(iso_ts: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    except ValueError:
        return iso_ts
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    delta = datetime.now(timezone.utc) - dt
    seconds = max(0, int(delta.total_seconds()))
    if seconds < 60:
        return "just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    return f"{days}d ago"


def _jump_to_lead(
    lead_id: int, target_page: str, *, return_page: str | None = None
) -> None:
    st.session_state["selected_lead_id"] = lead_id
    if return_page:
        st.session_state["_return_page"] = return_page
    set_navigation(target_page)


_AVATAR_TONES: tuple[tuple[str, str], ...] = (
    ("#ECFDF5", "#047857"),
    ("#EFF6FF", "#1D4ED8"),
    ("#F5F3FF", "#6D28D9"),
    ("#FFFBEB", "#B45309"),
    ("#FFF1F2", "#BE123C"),
    ("#F0FDFA", "#0F766E"),
)


def avatar_tone(lead_id: int) -> tuple[str, str]:
    """Return a deterministic light-tint background/foreground pair for a lead avatar."""
    return _AVATAR_TONES[abs(int(lead_id)) % len(_AVATAR_TONES)]


def lead_initials(item: dict) -> str:
    """Return up to two uppercase initials from a lead's contact or company name."""
    raw = (item.get("contact_name") or item.get("company_name") or "L").strip()
    parts = [part for part in raw.split() if part]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return raw[:2].upper()
