from __future__ import annotations

import csv
import html
import io
from collections import Counter
from datetime import datetime
from math import ceil

import altair as alt
import pandas as pd
import streamlit as st

from ui.client import ApiRequestError, api_request, fetch_all_leads, show_api_error
from ui.components import (
    _format_currency_compact,
    _format_relative_time,
    _jump_to_lead,
    _svg_icon,
    avatar_tone,
    lead_initials,
    render_page_header,
    set_navigation,
)

_STAGE_COLORS = {
    "New Leads": "#38BDF8",
    "Contacted": "#FBBF24",
    "Qualified": "#4EDEA3",
    "Proposal": "#A78BFA",
    "Closed Won": "#34D399",
}

_STATUS_COLORS = {
    "New": "#38BDF8",
    "Contacted": "#FBBF24",
    "Qualified": "#4EDEA3",
    "Proposal": "#A78BFA",
    "Won": "#34D399",
    "Lost": "#FB7185",
}

_INDUSTRY_PALETTE = ["#4EDEA3", "#38BDF8", "#A78BFA", "#FBBF24", "#FB7185", "#34D399"]


def _compact_pipeline_label(card: dict) -> str:
    name = str(card.get("company_name", "")).strip()
    if len(name) > 20:
        name = name[:19].rstrip() + "…"
    parts: list[str] = []
    if card.get("estimated_value") is not None:
        parts.append(_format_currency_compact(card["estimated_value"]))
    if card.get("latest_score") is not None:
        parts.append(f"Score {card['latest_score']}")
    else:
        parts.append("Unscored")
    return f"{name} · {' · '.join(parts)}"


def _priority_badge_class(priority: str) -> str:
    lower = priority.lower()
    if "high" in lower:
        return "sg-prio-high"
    if "medium" in lower:
        return "sg-prio-med"
    return "sg-prio-low"


def _score_meter_html(score: int | float | None) -> str:
    """Render numeric AI score with a 10-segment color meter matching the SaaS table."""
    if score is None:
        return "<div class='sg-score-wrap'><span class='sg-lead-secondary'>Unscored</span></div>"
    val = max(0, min(100, int(round(float(score)))))
    filled = max(1, min(10, round(val / 10))) if val > 0 else 0
    if val >= 75:
        tier, bar_hex = "High", "#10B981"
    elif val >= 50:
        tier, bar_hex = "Medium", "#F59E0B"
    else:
        tier, bar_hex = "Low", "#F43F5E"
    segs = "".join(
        f"<span class='sg-score-seg' style='background:{bar_hex if i < filled else 'var(--sg-hairline)'};'></span>"
        for i in range(10)
    )
    spark = "<span style='color:#F59E0B;font-size:13px;'>✦</span>"
    return (
        f"<div class='sg-score-wrap'>"
        f"<div class='sg-score-top'><span>{val}</span>{spark}</div>"
        f"<div class='sg-score-bars'>{segs}<span class='sg-score-tier'>{tier}</span></div>"
        f"</div>"
    )


def _build_followups_csv(rows: list[dict]) -> bytes:
    """Serialize filtered follow-up recommendations to CSV bytes."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["lead_id", "contact_name", "company_name", "lead_status", "score", "priority", "title", "reason", "recommended_channel", "suggested_action"]
    )
    for rec in rows:
        writer.writerow(
            [
                rec.get("lead_id"),
                rec.get("contact_name") or "",
                rec.get("company_name") or "",
                rec.get("lead_status") or "",
                rec.get("score") if rec.get("score") is not None else "",
                rec.get("priority") or "",
                rec.get("title") or "",
                rec.get("reason") or "",
                rec.get("recommended_channel") or "",
                rec.get("suggested_action") or "",
            ]
        )
    return buf.getvalue().encode("utf-8")


def _pipeline_score_badge(score: int | float | None) -> str:
    """Return a compact semantic score pill for Pipeline Board cards."""
    if score is None:
        return (
            "<span style='font-size:11px;font-weight:500;padding:2px 7px;border-radius:999px;"
            "background:var(--sg-badge-zinc-bg);color:var(--sg-badge-zinc-ink);"
            "border:1px solid var(--sg-badge-zinc-border);white-space:nowrap;'>Unscored</span>"
        )
    val = int(round(float(score)))
    if val >= 75:
        bg, fg, bd = "var(--sg-badge-green-bg)", "var(--sg-badge-green-ink)", "var(--sg-badge-green-border)"
    elif val >= 50:
        bg, fg, bd = "var(--sg-badge-amber-bg)", "var(--sg-badge-amber-ink)", "var(--sg-badge-amber-border)"
    else:
        bg, fg, bd = "var(--sg-badge-rose-bg)", "var(--sg-badge-rose-ink)", "var(--sg-badge-rose-border)"
    return (
        f"<span style='font-size:11px;font-weight:600;padding:2px 7px;border-radius:999px;"
        f"background:{bg};color:{fg};border:1px solid {bd};white-space:nowrap;'>Score {val}</span>"
    )


_STAGE_TINTS = {
    "New Leads": ("var(--sg-badge-blue-bg)", "var(--sg-badge-blue-border)"),
    "Contacted": ("var(--sg-badge-amber-bg)", "var(--sg-badge-amber-border)"),
    "Qualified": ("var(--sg-badge-green-bg)", "var(--sg-badge-green-border)"),
    "Proposal": ("var(--sg-badge-indigo-bg)", "var(--sg-badge-indigo-border)"),
    "Closed Won": ("var(--sg-total-bg)", "var(--sg-total-border)"),
}


def _render_pipeline_board(stages: list[dict]) -> None:
    """Render Pipeline Board stages with tinted stage headers and structured Kanban cards."""
    st.markdown(
        f"""
        <header class="sg-page-header" style="margin-top:0.75rem;margin-bottom:1rem;padding-bottom:0.85rem;">
            <div class="sg-page-header-left">
                <div class="sg-page-icon-box" style="width:3rem;height:3rem;border-radius:13px;">{_svg_icon("trend", 23)}</div>
                <div class="sg-page-header-text">
                    <h2 style="margin:0;font-family:'Times New Roman',Times,Georgia,serif;font-size:1.75rem;font-weight:700;line-height:1.15;color:var(--sg-ink);">Pipeline Board</h2>
                    <p style="margin:0.2rem 0 0;font-family:'Times New Roman',Times,Georgia,serif;font-style:italic;font-size:0.95rem;color:var(--sg-ink-muted);">Track and manage your leads across all stages</p>
                </div>
            </div>
            <span class="sg-page-scope">{_svg_icon("activity", 14)}<span>Live stages</span></span>
        </header>
        """,
        unsafe_allow_html=True,
    )
    if not stages:
        st.info("No pipeline stages available yet.")
        return

    stage_cols = st.columns(len(stages), gap="small")
    for col, stage in zip(stage_cols, stages):
        accent = _STAGE_COLORS.get(stage["label"], "#10B981")
        tint_bg, tint_bd = _STAGE_TINTS.get(
            stage["label"], ("var(--sg-surface-low)", "var(--sg-hairline)")
        )
        val_summary = (
            _format_currency_compact(stage["total_value"])
            if stage["total_value"] > 0
            else "No deal value"
        )
        with col:
            st.markdown(
                f"""
                <div class="sg-stage-card" style="background:{tint_bg};border:1px solid {tint_bd};border-top:3px solid {accent};padding:0.8rem 0.9rem;">
                    <div class="sg-stage-title" style="font-family:'Times New Roman',Times,Georgia,serif;font-size:1rem;font-weight:700;">
                        <span style="display:inline-flex;align-items:center;gap:0.42rem;">
                            <span style="width:8px;height:8px;border-radius:999px;background:{accent};display:inline-block;"></span>
                            {html.escape(stage['label'])}
                        </span>
                        <span class="sg-tag-pill" style="background:var(--sg-surface);font-weight:700;">{stage['count']}</span>
                    </div>
                    <div class="sg-stage-meta" style="font-family:'Times New Roman',Times,Georgia,serif;font-style:italic;margin-top:0.25rem;">{html.escape(val_summary)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            stage_leads = stage.get("leads", [])
            with st.container(height=540, border=False):
                if not stage_leads:
                    with st.container(border=True):
                        st.caption("No leads in stage.")
                for card in stage_leads:
                    lid = int(card["lead_id"])
                    company = html.escape(str(card.get("company_name") or "—"))
                    contact = html.escape(str(card.get("contact_name") or "Unassigned"))
                    industry = html.escape(str(card.get("industry") or "—"))
                    score_html = _pipeline_score_badge(card.get("latest_score"))
                    est_val = card.get("estimated_value")
                    meta_txt = (
                        _format_currency_compact(est_val)
                        if est_val is not None
                        else f"Lead #{lid}"
                    )
                    with st.container(border=True):
                        st.markdown(
                            f"""
                            <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:0.4rem;margin-bottom:0.2rem;">
                                <div style="font-family:'Times New Roman',Times,Georgia,serif;font-size:14px;font-weight:700;color:var(--sg-ink);line-height:1.28;">{company}</div>
                                {score_html}
                            </div>
                            <div style="font-family:'Times New Roman',Times,Georgia,serif;font-size:12.5px;color:var(--sg-ink-muted);margin-bottom:0.5rem;line-height:1.35;">
                                {contact} · {industry}
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        foot_meta, foot_btn = st.columns([0.95, 1.05], gap="small")
                        foot_meta.markdown(
                            f"<div style='padding-top:0.35rem;font-family:\"Times New Roman\",Times,Georgia,serif;font-size:12.5px;font-weight:700;color:var(--sg-ink-body);white-space:nowrap;'>{html.escape(meta_txt)}</div>",
                            unsafe_allow_html=True,
                        )
                        if foot_btn.button(
                            "Open ›",
                            key=f"pipe_{stage['stage']}_{lid}",
                            type="secondary",
                            use_container_width=True,
                        ):
                            _jump_to_lead(lid, "Leads", return_page="Dashboard")
                            st.rerun()
            if stage_leads and st.button(
                f"View all {stage['count']} in Leads",
                key=f"pipe_view_all_{stage['stage']}",
                icon=":material/open_in_new:",
                type="secondary",
                use_container_width=True,
            ):
                st.session_state["lead_status_filter"] = stage["stage"]
                st.session_state["lead_directory_page"] = 1
                st.session_state["_return_page"] = "Dashboard"
                set_navigation("Leads")
                st.rerun()


def _render_followup_recommendations(recs: list[dict], leads_by_id: dict[int, dict]) -> None:
    """Render the full-width Follow-up Recommendations table matching the SaaS reference."""
    st.markdown(
        f"""
        <div class="sg-chart-header" style="margin-top:0.85rem;margin-bottom:0.2rem;">
            <span class="sg-chart-title" style="font-size:1.15rem;">{_svg_icon("sparkles", 17)}Follow-up Recommendations</span>
            <span class="sg-tag-pill">{len(recs)} prioritized</span>
        </div>
        <div class="sg-chart-sub" style="margin-bottom:0.65rem;">Ranked by AI readiness score, stage signals, and recent engagement</div>
        """,
        unsafe_allow_html=True,
    )
    if not recs:
        st.info("No follow-up recommendations right now.")
        return

    prio_counts = Counter(str(rec.get("priority") or "Medium Priority") for rec in recs)
    tab_items = [
        ("All", f"All Follow-ups ({len(recs)})"),
        ("High Priority", f"High Priority ({prio_counts.get('High Priority', 0)})"),
        ("Medium Priority", f"Medium ({prio_counts.get('Medium Priority', 0)})"),
        ("Low Priority", f"Low ({prio_counts.get('Low Priority', 0)})"),
    ]
    cur_prio_tab = st.session_state.get("dash_followup_tab", "All")
    tab_cols = st.columns([1.2, 1.05, 0.9, 0.85, 2.1, 0.85], gap="small")
    for col, (tab_key, tab_label) in zip(tab_cols[:4], tab_items):
        is_sel = cur_prio_tab == tab_key
        if col.button(
            tab_label,
            key=f"dash_ftab_{tab_key}",
            type="secondary" if is_sel else "tertiary",
            use_container_width=True,
        ):
            st.session_state["dash_followup_tab"] = tab_key
            st.session_state["dash_followup_page"] = 1
            st.rerun()

    f_cols = st.columns([2.2, 1.0, 1.0, 1.0, 0.75], gap="small")
    q = f_cols[0].text_input(
        "Search follow-ups",
        placeholder="Search follow-ups, companies, contacts or insights...",
        key="dash_followup_query",
        label_visibility="collapsed",
    )
    channels = sorted({str(rec.get("recommended_channel") or "email").title() for rec in recs})
    ch_filter = f_cols[1].selectbox(
        "Channel",
        ["All channels"] + channels,
        key="dash_followup_channel",
        label_visibility="collapsed",
    )
    stages_avail = sorted({str(rec.get("lead_status") or "") for rec in recs if rec.get("lead_status")})
    st_filter = f_cols[2].selectbox(
        "Stage",
        ["All stages"] + stages_avail,
        key="dash_followup_stage",
        label_visibility="collapsed",
    )
    sort_by = f_cols[3].selectbox(
        "Sort",
        ["Highest Score", "Company A–Z", "Newest"],
        key="dash_followup_sort",
        label_visibility="collapsed",
    )
    if f_cols[4].button("Reset", icon=":material/filter_alt_off:", key="dash_followup_reset", use_container_width=True):
        st.session_state["dash_followup_tab"] = "All"
        st.session_state["dash_followup_query"] = ""
        st.session_state["dash_followup_channel"] = "All channels"
        st.session_state["dash_followup_stage"] = "All stages"
        st.session_state["dash_followup_page"] = 1
        st.rerun()

    q_norm = q.strip().casefold()
    filtered = [
        rec
        for rec in recs
        if (cur_prio_tab == "All" or rec.get("priority") == cur_prio_tab)
        and (ch_filter == "All channels" or str(rec.get("recommended_channel") or "email").title() == ch_filter)
        and (st_filter == "All stages" or rec.get("lead_status") == st_filter)
        and (
            not q_norm
            or any(
                q_norm in str(rec.get(k) or "").casefold()
                for k in ("company_name", "contact_name", "title", "reason", "suggested_action")
            )
        )
    ]

    if sort_by == "Company A–Z":
        filtered.sort(key=lambda r: str(r.get("company_name") or "").casefold())
    elif sort_by == "Newest":
        filtered.sort(key=lambda r: str(r.get("timestamp") or ""), reverse=True)
    else:
        filtered.sort(key=lambda r: float(r.get("score") or 0), reverse=True)

    tab_cols[-1].download_button(
        "Export",
        data=_build_followups_csv(filtered),
        file_name="salesgenie_followups.csv",
        mime="text/csv",
        icon=":material/download:",
        key="dash_followup_export",
        use_container_width=True,
    )

    if not filtered:
        st.info("No follow-up recommendations match these filters.")
        return

    page_size = 6
    page_count = max(1, ceil(len(filtered) / page_size))
    page = min(st.session_state.get("dash_followup_page", 1), page_count)
    st.session_state["dash_followup_page"] = page
    start = (page - 1) * page_size
    visible = filtered[start : start + page_size]

    with st.container(border=True):
        col_widths = [1.55, 1.4, 1.1, 1.95, 1.18, 0.68, 1.35, 0.95]
        hdrs = st.columns(col_widths, gap="small")
        for col, lbl in zip(
            hdrs,
            ("Leads", "Company", "AI Score", "AI Insight", "Priority", "Channel", "Next Action", "Open"),
        ):
            col.markdown(f"<div class='sg-leads-thead'>{html.escape(lbl)}</div>", unsafe_allow_html=True)

        for rec in visible:
            lid = int(rec["lead_id"])
            lead_info = leads_by_id.get(lid, {})
            bg_hex, fg_hex = avatar_tone(lid)
            initials = html.escape(lead_initials(rec))
            contact = html.escape(rec.get("contact_name") or "Unassigned")
            stage_lbl = html.escape(rec.get("lead_status") or lead_info.get("lead_status") or "")
            company = html.escape(rec.get("company_name") or "—")
            industry = html.escape(lead_info.get("industry") or f"Lead #{lid}")
            insight_title = html.escape(rec.get("title") or "Recommended follow-up")
            insight_reason = html.escape(rec.get("reason") or "")
            prio = str(rec.get("priority") or "Medium Priority")
            prio_cls = _priority_badge_class(prio)
            channel = html.escape(str(rec.get("recommended_channel") or "email").title())
            action = html.escape(rec.get("suggested_action") or "")

            r_cols = st.columns(col_widths, gap="small")
            r_cols[0].markdown(
                f"<div class='sg-lead-cell'>"
                f"<div class='sg-lead-avatar' style='background:{bg_hex};color:{fg_hex};'>{initials}</div>"
                f"<div><div class='sg-lead-primary'>{contact}</div>"
                f"<div class='sg-lead-secondary'>{stage_lbl}</div></div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            r_cols[1].markdown(
                f"<div style='padding-top:0.15rem;'>"
                f"<div class='sg-lead-primary'>{company}</div>"
                f"<div class='sg-lead-secondary'>{industry}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            r_cols[2].markdown(_score_meter_html(rec.get("score")), unsafe_allow_html=True)
            r_cols[3].markdown(
                f"<div style='padding-top:0.1rem;'>"
                f"<div class='sg-lead-primary'>{insight_title}</div>"
                f"<div class='sg-lead-secondary'>{insight_reason}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            r_cols[4].markdown(
                f"<div style='padding-top:0.35rem;'><span class='sg-prio-badge {prio_cls}' style='white-space:nowrap;font-size:12px;'>{html.escape(prio)}</span></div>",
                unsafe_allow_html=True,
            )
            r_cols[5].markdown(
                f"<div style='padding-top:0.4rem;' class='sg-lead-secondary'>{channel}</div>",
                unsafe_allow_html=True,
            )
            r_cols[6].markdown(
                f"<div style='padding-top:0.15rem;' class='sg-lead-secondary'>{action}</div>",
                unsafe_allow_html=True,
            )
            if r_cols[7].button(
                "Open",
                key=f"rec_open_{lid}",
                icon=":material/chevron_right:",
                type="secondary",
                use_container_width=True,
            ):
                _jump_to_lead(lid, "Leads", return_page="Dashboard")
                st.rerun()
            st.markdown("<div class='sg-lead-row-divider'></div>", unsafe_allow_html=True)

        p_left, p_prev, p_lbl, p_next = st.columns([2.6, 0.9, 1.0, 0.9], gap="small")
        p_left.markdown(
            f"<div style='padding-top:0.45rem; font-size:0.84rem; color:var(--sg-ink-muted);'>"
            f"Showing <strong style='color:var(--sg-ink);'>{start + 1}–{start + len(visible)}</strong> of {len(filtered)} follow-ups</div>",
            unsafe_allow_html=True,
        )
        if p_prev.button(
            "Previous",
            key="dash_followup_prev",
            icon=":material/chevron_left:",
            disabled=page <= 1,
            use_container_width=True,
        ):
            st.session_state["dash_followup_page"] = page - 1
            st.rerun()
        p_lbl.markdown(
            f"<div style='text-align:center; padding-top:0.45rem; font-size:0.82rem; color:var(--sg-ink-muted);'>"
            f"Page {page} of {page_count}</div>",
            unsafe_allow_html=True,
        )
        if p_next.button(
            "Next",
            key="dash_followup_next",
            icon=":material/chevron_right:",
            disabled=page >= page_count,
            use_container_width=True,
        ):
            st.session_state["dash_followup_page"] = page + 1
            st.rerun()


def _render_recent_automation_activity(items: list[dict]) -> None:
    """Render the clean SaaS Recent Automation Activity card matching the workspace feed."""
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="sg-chart-header">
                <span class="sg-chart-title">{_svg_icon("activity", 17)}Recent Automation Activity</span>
                <span class="sg-tag-pill">Across your workspace</span>
            </div>
            <div class="sg-chart-sub" style="margin-bottom:0.35rem;">Latest AI scoring, company insights, and outreach updates</div>
            """,
            unsafe_allow_html=True,
        )
        if not items:
            st.info("No automation activity recorded yet.")
            return
        icon_map = {
            "score": "sparkles",
            "insight": "trend",
            "outreach": "send",
        }
        for idx, item in enumerate(items[:8]):
            rel = _format_relative_time(item["timestamp"])
            icon_key = icon_map.get(str(item.get("kind") or "").lower(), "activity")
            row_left, row_right = st.columns([5.2, 0.85], gap="small")
            row_left.markdown(
                f"""
                <div class="sg-activity-row" style="border-bottom:none;padding:0.35rem 0;">
                    <div class="sg-activity-icon">{_svg_icon(icon_key, 15)}</div>
                    <div style="flex:1;min-width:0;">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;">
                            <span class="sg-lead-primary">{html.escape(item['title'])}</span>
                            <span class="sg-score-note">{html.escape(rel)}</span>
                        </div>
                        <div class="sg-lead-secondary" style="margin-top:0.15rem;">{html.escape(item['description'])}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            lid = item.get("lead_id")
            if lid is not None:
                if row_right.button(
                    "View",
                    key=f"act_open_{idx}_{lid}",
                    icon=":material/chevron_right:",
                    type="secondary",
                    use_container_width=True,
                ):
                    _jump_to_lead(int(lid), "Leads", return_page="Dashboard")
                    st.rerun()
            st.markdown("<div class='sg-lead-row-divider'></div>", unsafe_allow_html=True)


_STAGE_SHORT_LABELS = {
    "New Leads": "New",
    "Contacted": "Contacted",
    "Qualified": "Qualified",
    "Proposal": "Proposal",
    "Closed Won": "Won",
}


def _chart_card_header(icon_name: str, title: str, subtitle: str, pill_text: str) -> None:
    """Render a consistent chart card header with a mint icon tile and serif title."""
    st.markdown(
        f"""
        <div class="sg-chart-header">
            <span class="sg-chart-title"><span class="sg-chart-icon">{_svg_icon(icon_name, 16)}</span>{html.escape(title)}</span>
            <span class="sg-tag-pill">{html.escape(pill_text)}</span>
        </div>
        <div class="sg-chart-sub">{html.escape(subtitle)}</div>
        """,
        unsafe_allow_html=True,
    )


def _render_stage_bar_chart(stages: list[dict], *, is_dark: bool = True) -> None:
    rows = [
        {
            "Stage": _STAGE_SHORT_LABELS.get(stage["label"], stage["label"]),
            "FullStage": stage["label"],
            "Leads": int(stage["count"]),
            "Value": _format_currency_compact(float(stage.get("total_value") or 0)),
        }
        for stage in stages
    ]
    df = pd.DataFrame(rows)
    order = [row["Stage"] for row in rows]
    domain = order
    color_range = [
        _STAGE_COLORS.get(row["FullStage"], "#4EDEA3" if is_dark else "#006C49")
        for row in rows
    ]

    axis_label = "#C1C8C2" if is_dark else "#374151"
    axis_domain = "#3C4A42" if is_dark else "#D1D5DB"
    grid_color = "#242C27" if is_dark else "#E5E7EB"
    y_label = "#A7B8AE" if is_dark else "#4B5563"
    val_label = "#EBF3EB" if is_dark else "#111827"

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=38)
        .encode(
            x=alt.X(
                "Stage:N",
                sort=order,
                axis=alt.Axis(
                    title=None,
                    labelAngle=0,
                    labelOverlap=False,
                    labelFont="Times New Roman",
                    labelFontSize=12.5,
                    labelColor=axis_label,
                    tickSize=0,
                    domainColor=axis_domain,
                ),
            ),
            y=alt.Y(
                "Leads:Q",
                axis=alt.Axis(
                    title=None,
                    gridColor=grid_color,
                    labelFont="Times New Roman",
                    labelFontSize=12,
                    labelColor=y_label,
                    tickSize=0,
                    domain=False,
                ),
            ),
            color=alt.Color(
                "Stage:N",
                scale=alt.Scale(domain=domain, range=color_range),
                legend=None,
            ),
            tooltip=["FullStage:N", "Leads:Q", "Value:N"],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(dy=-9, font="Times New Roman", fontSize=14, fontWeight="bold", color=val_label)
        .encode(
            x=alt.X("Stage:N", sort=order),
            y=alt.Y("Leads:Q"),
            text=alt.Text("Leads:Q"),
        )
    )
    chart = (
        (bars + labels)
        .properties(height=255)
        .configure_view(strokeWidth=0)
        .configure(background="transparent")
    )
    st.altair_chart(chart, use_container_width=True)


def _render_status_donut_chart(leads: list[dict], *, is_dark: bool = True) -> None:
    counts = Counter(lead["lead_status"] for lead in leads)
    statuses = ["New", "Contacted", "Qualified", "Proposal", "Won", "Lost"]
    total = sum(counts.values()) or 1
    rows = [
        {
            "Status": status,
            "LegendLabel": f"{status}   {int(counts.get(status, 0))}",
            "Count": int(counts.get(status, 0)),
            "Share": f"{(counts.get(status, 0) / total) * 100:.1f}%",
        }
        for status in statuses
        if counts.get(status, 0) > 0
    ]
    if not rows:
        st.info("No lead distribution data yet.")
        return

    df = pd.DataFrame(rows)
    domain = [row["LegendLabel"] for row in rows]
    color_range = [_STATUS_COLORS[row["Status"]] for row in rows]

    legend_label = "#DDE4DD" if is_dark else "#1F2937"
    center_num_ink = "#EBF3EB" if is_dark else "#111827"
    center_sub_ink = "#C1C8C2" if is_dark else "#4B5563"

    donut = (
        alt.Chart(df)
        .mark_arc(innerRadius=54, outerRadius=86, cornerRadius=4, padAngle=0.03)
        .encode(
            theta=alt.Theta("Count:Q"),
            color=alt.Color(
                "LegendLabel:N",
                scale=alt.Scale(domain=domain, range=color_range),
                legend=alt.Legend(
                    title=None,
                    orient="right",
                    offset=14,
                    rowPadding=9,
                    labelFont="Times New Roman",
                    labelColor=legend_label,
                    labelFontSize=13,
                    symbolType="circle",
                    symbolSize=95,
                ),
            ),
            tooltip=["Status:N", "Count:Q", "Share:N"],
        )
    )
    center_df = pd.DataFrame([{"label": str(len(leads)), "sub": "Total"}])
    center_num = (
        alt.Chart(center_df)
        .mark_text(font="Times New Roman", fontSize=28, fontWeight="bold", color=center_num_ink, dy=-6)
        .encode(text="label:N")
    )
    center_sub = (
        alt.Chart(center_df)
        .mark_text(font="Times New Roman", fontSize=13, color=center_sub_ink, dy=15)
        .encode(text="sub:N")
    )
    chart = (
        (donut + center_num + center_sub)
        .properties(height=255)
        .configure_view(strokeWidth=0)
        .configure(background="transparent")
    )
    st.altair_chart(chart, use_container_width=True)


def _render_lead_trend_chart(leads: list[dict], *, is_dark: bool = True) -> None:
    day_counts: Counter[str] = Counter()
    for lead in leads:
        raw = str(lead.get("created_at") or "")
        if len(raw) >= 10:
            day_counts[raw[:10]] += 1
    if not day_counts:
        st.info("No lead creation timeline data yet.")
        return

    sorted_days = sorted(day_counts.keys())[-10:]
    rows = []
    for day in sorted_days:
        try:
            label = datetime.strptime(day, "%Y-%m-%d").strftime("%b %d")
        except ValueError:
            label = day
        rows.append({"Date": label, "SortKey": day, "Leads": day_counts[day]})

    df = pd.DataFrame(rows)
    line_color = "#4EDEA3" if is_dark else "#10B981"
    stop0 = "rgba(78, 222, 163, 0.28)" if is_dark else "rgba(16, 185, 129, 0.24)"
    stop1 = "rgba(78, 222, 163, 0.02)" if is_dark else "rgba(16, 185, 129, 0.02)"
    axis_label = "#C1C8C2" if is_dark else "#374151"
    grid_color = "#242C27" if is_dark else "#E5E7EB"

    area = (
        alt.Chart(df)
        .mark_area(
            line={"color": line_color, "strokeWidth": 2.5},
            point={"color": line_color, "size": 60},
            color=alt.Gradient(
                gradient="linear",
                stops=[
                    alt.GradientStop(color=stop0, offset=0),
                    alt.GradientStop(color=stop1, offset=1),
                ],
                x1=1, x2=1, y1=1, y2=0,
            ),
        )
        .encode(
            x=alt.X(
                "Date:N",
                sort=list(df["Date"]),
                axis=alt.Axis(
                    title=None,
                    labelAngle=0,
                    labelOverlap=True,
                    labelFont="Times New Roman",
                    labelFontSize=12,
                    labelColor=axis_label,
                    tickSize=0,
                ),
            ),
            y=alt.Y(
                "Leads:Q",
                axis=alt.Axis(
                    title=None,
                    gridColor=grid_color,
                    labelFont="Times New Roman",
                    labelFontSize=12,
                    labelColor=axis_label,
                    tickSize=0,
                    domain=False,
                ),
            ),
            tooltip=["Date:N", "Leads:Q"],
        )
        .properties(height=230)
        .configure_view(strokeWidth=0)
        .configure(background="transparent")
    )
    st.altair_chart(area, use_container_width=True)


def _render_industries_chart(leads: list[dict], *, is_dark: bool = True) -> None:
    counts = Counter((lead.get("industry") or "Other").strip() or "Other" for lead in leads)
    top = counts.most_common(6)
    if not top:
        st.info("No industry data available yet.")
        return

    rows = [
        {"Industry": name, "Leads": count}
        for name, count in top
    ]
    df = pd.DataFrame(rows)
    domain = [r["Industry"] for r in rows]
    color_range = [_INDUSTRY_PALETTE[i % len(_INDUSTRY_PALETTE)] for i in range(len(rows))]
    axis_label = "#C1C8C2" if is_dark else "#374151"
    grid_color = "#242C27" if is_dark else "#E5E7EB"
    val_label = "#EBF3EB" if is_dark else "#111827"

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=34)
        .encode(
            x=alt.X(
                "Industry:N",
                sort="-y",
                axis=alt.Axis(
                    title=None,
                    labelAngle=0,
                    labelLimit=100,
                    labelFont="Times New Roman",
                    labelFontSize=11.5,
                    labelColor=axis_label,
                    tickSize=0,
                ),
            ),
            y=alt.Y(
                "Leads:Q",
                axis=alt.Axis(
                    title=None,
                    gridColor=grid_color,
                    labelFont="Times New Roman",
                    labelFontSize=12,
                    labelColor=axis_label,
                    tickSize=0,
                    domain=False,
                ),
            ),
            color=alt.Color(
                "Industry:N",
                scale=alt.Scale(domain=domain, range=color_range),
                legend=None,
            ),
            tooltip=["Industry:N", "Leads:Q"],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(dy=-8, font="Times New Roman", fontSize=13.5, fontWeight="bold", color=val_label)
        .encode(
            x=alt.X("Industry:N", sort="-y"),
            y=alt.Y("Leads:Q"),
            text=alt.Text("Leads:Q"),
        )
    )
    chart = (
        (bars + labels)
        .properties(height=230)
        .configure_view(strokeWidth=0)
        .configure(background="transparent")
    )
    st.altair_chart(chart, use_container_width=True)


def render_dashboard() -> None:
    render_page_header(
        "Revenue Operations",
        "Dashboard & Analytics",
        "Real-time pipeline health, interactive stage analytics, and prioritized follow-up actions.",
        icon_name="dashboard",
    )

    period_options = {
        "All Time": "all_time",
        "This Month": "this_month",
        "This Quarter": "this_quarter",
        "This Year": "this_year",
    }
    ctrl_spacer, ctrl_period, ctrl_refresh, ctrl_save = st.columns(
        [2.6, 1.15, 0.9, 1.15], gap="small"
    )
    with ctrl_period:
        selected_label = st.selectbox(
            "Period",
            list(period_options.keys()),
            key="dashboard_period",
            label_visibility="collapsed",
        )
        period_key = period_options.get(selected_label, "all_time")
    with ctrl_refresh:
        if st.button(
            "Refresh",
            icon=":material/refresh:",
            type="secondary",
            use_container_width=True,
        ):
            st.rerun()
    with ctrl_save:
        if st.button(
            "Save snapshot",
            icon=":material/bookmark_add:",
            type="primary",
            use_container_width=True,
        ):
            try:
                snap = api_request(
                    "POST",
                    "/api/v1/analytics/refresh",
                    params={"period": period_key},
                )
                st.success(f"Saved analytics snapshot #{snap.get('analytics_id')}.")
            except ApiRequestError as error:
                show_api_error(error)

    try:
        summary = api_request(
            "GET",
            "/api/v1/analytics/summary",
            params={"period": period_key},
        )
        leads = fetch_all_leads()
    except ApiRequestError as error:
        show_api_error(error)
        return

    kpis = summary["kpis"]
    conv_delta = kpis.get("conversion_rate_delta")
    conv_sub = (
        f"{'+' if conv_delta >= 0 else ''}{conv_delta:.1f}% vs prior period"
        if conv_delta is not None
        else f"{kpis['won_leads']} of {kpis['total_leads']} leads won"
    )
    pipe_delta = kpis.get("pipeline_value_delta_pct")
    if pipe_delta is not None:
        pipe_sub = f"{'+' if pipe_delta >= 0 else ''}{pipe_delta:.1f}% vs prior period"
    elif kpis["valued_leads_count"] > 0:
        pipe_sub = f"{kpis['valued_leads_count']} valued deals"
    else:
        pipe_sub = "Set deal values in Leads"

    resp_val = kpis.get("avg_response_time_hours")
    resp_display = f"{resp_val:.1f}h" if resp_val is not None else "—"
    resp_delta = kpis.get("avg_response_time_delta_minutes")
    resp_sub = (
        f"{resp_delta:+.0f} min vs prior period"
        if resp_delta is not None
        else ("From logged activities" if resp_val is not None else "No activity data yet")
    )
    cycle_val = kpis.get("avg_sales_cycle_days")
    cycle_display = f"{cycle_val:.0f} days" if cycle_val is not None else "—"
    cycle_delta = kpis.get("avg_sales_cycle_delta_days")
    cycle_sub = (
        f"{cycle_delta:+.1f} days vs prior period"
        if cycle_delta is not None
        else ("Created to Won average" if cycle_val is not None else "No closed won deals yet")
    )

    kpi_cards = [
        (
            "Conversion Rate",
            f"{kpis['conversion_rate']:.1f}%",
            conv_sub,
            "trend",
            "var(--sg-badge-blue-bg)",
            "var(--sg-badge-blue-ink)",
            "#3B82F6",
        ),
        (
            "Pipeline Value",
            _format_currency_compact(kpis["pipeline_value"]),
            pipe_sub,
            "dollar",
            "var(--sg-badge-green-bg)",
            "var(--sg-badge-green-ink)",
            "#10B981",
        ),
        (
            "Avg Response Time",
            resp_display,
            resp_sub,
            "clock",
            "var(--sg-badge-indigo-bg)",
            "var(--sg-badge-indigo-ink)",
            "#8B5CF6",
        ),
        (
            "Avg Sales Cycle",
            cycle_display,
            cycle_sub,
            "calendar",
            "var(--sg-badge-amber-bg)",
            "var(--sg-badge-amber-ink)",
            "#F59E0B",
        ),
    ]
    kpi_cols = st.columns(4, gap="medium")
    spark_bars = (
        (6, 11, 16, 21, 26),
        (8, 14, 12, 19, 25),
        (10, 14, 18, 15, 24),
        (7, 12, 17, 20, 24),
    )
    for col, (label, value, sub, icon_name, circle_bg, circle_fg, accent_hex), heights in zip(
        kpi_cols, kpi_cards, spark_bars
    ):
        opacities = ("0.25", "0.4", "0.55", "0.75", "1")
        bars_svg = "".join(
            f'<rect x="{idx * 8}" y="{26 - h}" width="5" height="{h}" rx="2" fill="{accent_hex}" opacity="{opacities[idx]}"/>'
            for idx, h in enumerate(heights)
        )
        col.markdown(
            f"""
            <div class="sg-kpi-card" style="position:relative;overflow:hidden;text-align:center;padding:20px 18px 26px;">
                <div style="width:36px;height:36px;border-radius:999px;background:{circle_bg};color:{circle_fg};display:grid;place-items:center;margin:0 auto 0.6rem auto;">
                    {_svg_icon(icon_name, 16)}
                </div>
                <div class="sg-kpi-label" style="font-family:'Times New Roman',Times,Georgia,serif;font-size:18px !important;font-weight:700 !important;color:var(--sg-ink) !important;margin-bottom:0.25rem;">{html.escape(label)}</div>
                <div class="sg-kpi-value" style="font-family:'Times New Roman',Times,Georgia,serif;font-size:36px !important;font-weight:700 !important;line-height:1.15;margin:0.15rem 0 0.55rem 0;">{html.escape(value)}</div>
                <div style="height:1px;width:68%;margin:0 auto 0.55rem auto;background:var(--sg-hairline);"></div>
                <div class="sg-kpi-sub" style="font-family:'Times New Roman',Times,Georgia,serif;font-size:15px !important;font-weight:700 !important;color:var(--sg-ink-body) !important;justify-content:center;">{html.escape(sub)}</div>
                <svg viewBox="0 0 240 24" preserveAspectRatio="none" aria-hidden="true" style="position:absolute;left:0;bottom:0;width:100%;height:22px;opacity:0.55;pointer-events:none;">
                    <path d="M0,16 Q70,4 140,14 T240,10 L240,24 L0,24 Z" fill="{circle_bg}"/>
                </svg>
                <svg width="38" height="26" viewBox="0 0 38 26" aria-hidden="true" style="position:absolute;right:14px;bottom:10px;pointer-events:none;">{bars_svg}</svg>
            </div>
            """,
            unsafe_allow_html=True,
        )

    is_dark = st.session_state.get("ui_theme", "dark") == "dark"
    stages = summary.get("pipeline", [])
    chart_left, chart_right = st.columns(2, gap="medium")
    with chart_left:
        with st.container(border=True):
            _chart_card_header(
                "bar-chart",
                "Pipeline Funnel by Stage",
                "Active prospects distribution across pipeline stages",
                f"{len(stages)} stages",
            )
            if stages:
                _render_stage_bar_chart(stages, is_dark=is_dark)
            else:
                st.info("No pipeline stage data available.")

    with chart_right:
        with st.container(border=True):
            _chart_card_header(
                "clock",
                "Lead Status Breakdown",
                "Share of workspace leads by lifecycle stage",
                f"{len(leads)} total",
            )
            _render_status_donut_chart(leads, is_dark=is_dark)

    trend_left, ind_right = st.columns(2, gap="medium")
    with trend_left:
        with st.container(border=True):
            _chart_card_header(
                "trend",
                "Lead Intake Trend",
                "New leads created by date across workspace history",
                "Recent cohorts",
            )
            _render_lead_trend_chart(leads, is_dark=is_dark)

    with ind_right:
        with st.container(border=True):
            _chart_card_header(
                "building",
                "Top Industries",
                "Highest-volume prospect verticals in pipeline",
                "Top 6 segments",
            )
            _render_industries_chart(leads, is_dark=is_dark)

    leads_by_id = {int(item["lead_id"]): item for item in leads if item.get("lead_id") is not None}
    _render_pipeline_board(stages)
    _render_followup_recommendations(summary.get("follow_up_recommendations", []), leads_by_id)
    _render_recent_automation_activity(summary.get("recent_automation_activity", []))

    with st.expander("Saved analytics snapshots", expanded=False):
        try:
            history = api_request(
                "GET",
                "/api/v1/analytics/history",
                params={"period": period_key, "limit": 10},
            )
        except ApiRequestError as error:
            show_api_error(error)
            history = []
        if not history:
            st.info("No analytics snapshots saved for this period yet.")
        else:
            if len(history) >= 2:
                hist_df = pd.DataFrame(
                    [
                        {
                            "Snapshot": f"#{row['analytics_id']}",
                            "Conversion %": round(float(row["conversion_rate"]), 1),
                        }
                        for row in reversed(history)
                    ]
                )
                area_line = "#4EDEA3" if is_dark else "#006C49"
                area_stop0 = "rgba(78, 222, 163, 0.25)" if is_dark else "rgba(0, 108, 73, 0.18)"
                area_stop1 = "rgba(78, 222, 163, 0.02)" if is_dark else "rgba(0, 108, 73, 0.02)"
                area_axis = "#C1C8C2" if is_dark else "#3C4A42"
                area_grid = "#242C27" if is_dark else "#E8F0E9"
                trend_chart = (
                    alt.Chart(hist_df)
                    .mark_area(
                        line={"color": area_line, "strokeWidth": 2},
                        color=alt.Gradient(
                            gradient="linear",
                            stops=[
                                alt.GradientStop(color=area_stop0, offset=0),
                                alt.GradientStop(color=area_stop1, offset=1),
                            ],
                            x1=1, x2=1, y1=1, y2=0,
                        ),
                    )
                    .encode(
                        x=alt.X("Snapshot:N", sort=None, axis=alt.Axis(title=None, labelColor=area_axis)),
                        y=alt.Y("Conversion %:Q", axis=alt.Axis(title="Conversion %", gridColor=area_grid, labelColor=area_axis)),
                        tooltip=["Snapshot:N", "Conversion %:Q"],
                    )
                    .properties(height=160)
                    .configure_view(strokeWidth=0)
                    .configure(background="transparent")
                )
                st.altair_chart(trend_chart, use_container_width=True)

            st.dataframe(
                [
                    {
                        "Snapshot #": row["analytics_id"],
                        "Period": row["period"],
                        "Total Leads": row["total_leads"],
                        "Won": row["won_leads"],
                        "Conversion %": round(float(row["conversion_rate"]), 1),
                        "Pipeline Value": _format_currency_compact(float(row["pipeline_value"])),
                        "Saved At": str(row["computed_at"])[:19].replace("T", " "),
                    }
                    for row in history
                ],
                use_container_width=True,
                hide_index=True,
            )
