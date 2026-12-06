from __future__ import annotations

import html
from collections import Counter
from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from ui.client import ApiRequestError, api_request, fetch_all_leads, show_api_error
from ui.components import (
    _format_currency_compact,
    _format_relative_time,
    _jump_to_lead,
    _svg_icon,
    render_page_header,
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


_STAGE_SHORT_LABELS = {
    "New Leads": "New",
    "Contacted": "Contacted",
    "Qualified": "Qualified",
    "Proposal": "Proposal",
    "Closed Won": "Won",
}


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

    axis_label = "#C1C8C2" if is_dark else "#3C4A42"
    axis_domain = "#3C4A42" if is_dark else "#BBCABF"
    grid_color = "#242C27" if is_dark else "#E8F0E9"
    y_label = "#A7B8AE" if is_dark else "#4A5A51"
    val_label = "#EBF3EB" if is_dark else "#161D19"

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=36)
        .encode(
            x=alt.X(
                "Stage:N",
                sort=order,
                axis=alt.Axis(
                    title=None,
                    labelAngle=0,
                    labelOverlap=False,
                    labelFont="Instrument Sans",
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
                    labelFont="Spline Sans Mono",
                    labelFontSize=11.5,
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
        .mark_text(dy=-9, font="Mulish", fontSize=13.5, fontWeight="bold", color=val_label)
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
    domain = [row["Status"] for row in rows]
    color_range = [_STATUS_COLORS[s] for s in domain]

    legend_label = "#DDE4DD" if is_dark else "#161D19"
    center_num_ink = "#EBF3EB" if is_dark else "#161D19"
    center_sub_ink = "#C1C8C2" if is_dark else "#3C4A42"

    donut = (
        alt.Chart(df)
        .mark_arc(innerRadius=50, outerRadius=80, cornerRadius=4, padAngle=0.03)
        .encode(
            theta=alt.Theta("Count:Q"),
            color=alt.Color(
                "Status:N",
                scale=alt.Scale(domain=domain, range=color_range),
                legend=alt.Legend(
                    title=None,
                    orient="bottom",
                    columns=2,
                    columnPadding=18,
                    rowPadding=6,
                    labelFont="Instrument Sans",
                    labelColor=legend_label,
                    labelFontSize=12.5,
                    symbolType="circle",
                ),
            ),
            tooltip=["Status:N", "Count:Q", "Share:N"],
        )
    )
    center_df = pd.DataFrame([{"label": str(len(leads)), "sub": "Total"}])
    center_num = (
        alt.Chart(center_df)
        .mark_text(font="Mulish", fontSize=24, fontWeight="bold", color=center_num_ink, dy=-6)
        .encode(text="label:N")
    )
    center_sub = (
        alt.Chart(center_df)
        .mark_text(font="Instrument Sans", fontSize=12.5, color=center_sub_ink, dy=13)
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
    line_color = "#4EDEA3" if is_dark else "#006C49"
    stop0 = "rgba(78, 222, 163, 0.28)" if is_dark else "rgba(0, 108, 73, 0.22)"
    stop1 = "rgba(78, 222, 163, 0.02)" if is_dark else "rgba(0, 108, 73, 0.02)"
    axis_label = "#C1C8C2" if is_dark else "#3C4A42"
    grid_color = "#242C27" if is_dark else "#E8F0E9"

    area = (
        alt.Chart(df)
        .mark_area(
            line={"color": line_color, "strokeWidth": 2.5},
            point={"color": line_color, "size": 55},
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
                    labelFont="Instrument Sans",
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
                    labelFont="Spline Sans Mono",
                    labelFontSize=11.5,
                    labelColor=axis_label,
                    tickSize=0,
                    domain=False,
                ),
            ),
            tooltip=["Date:N", "Leads:Q"],
        )
        .properties(height=225)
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
    axis_label = "#C1C8C2" if is_dark else "#3C4A42"
    grid_color = "#242C27" if is_dark else "#E8F0E9"
    val_label = "#EBF3EB" if is_dark else "#161D19"

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=32)
        .encode(
            x=alt.X(
                "Industry:N",
                sort="-y",
                axis=alt.Axis(
                    title=None,
                    labelAngle=-15,
                    labelLimit=110,
                    labelFont="Instrument Sans",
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
                    labelFont="Spline Sans Mono",
                    labelFontSize=11.5,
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
        .mark_text(dy=-8, font="Mulish", fontSize=13, fontWeight="bold", color=val_label)
        .encode(
            x=alt.X("Industry:N", sort="-y"),
            y=alt.Y("Leads:Q"),
            text=alt.Text("Leads:Q"),
        )
    )
    chart = (
        (bars + labels)
        .properties(height=225)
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
        [0.55, 1.35, 1.05, 1.4], gap="small"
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
        ("Conversion Rate", f"{kpis['conversion_rate']:.1f}%", conv_sub, "trend"),
        ("Pipeline Value", _format_currency_compact(kpis["pipeline_value"]), pipe_sub, "dollar"),
        ("Avg Response Time", resp_display, resp_sub, "clock"),
        ("Avg Sales Cycle", cycle_display, cycle_sub, "calendar"),
    ]
    kpi_cols = st.columns(4, gap="medium")
    for col, (label, value, sub, icon_name) in zip(kpi_cols, kpi_cards):
        col.markdown(
            f"""
            <div class="sg-kpi-card">
                <div class="sg-kpi-top">
                    <span class="sg-kpi-label">{html.escape(label)}</span>
                    <span class="sg-kpi-icon">{_svg_icon(icon_name, 15)}</span>
                </div>
                <div class="sg-kpi-value">{html.escape(value)}</div>
                <div class="sg-kpi-sub">{html.escape(sub)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    is_dark = st.session_state.get("ui_theme", "dark") == "dark"
    stages = summary.get("pipeline", [])
    chart_left, chart_right = st.columns([1.35, 1.0], gap="medium")
    with chart_left:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="sg-chart-header">
                    <span class="sg-chart-title">{_svg_icon("bar-chart", 17)}Pipeline Funnel by Stage</span>
                    <span class="sg-tag-pill">{len(stages)} stages</span>
                </div>
                <div class="sg-chart-sub">Active prospect distribution across pipeline stages</div>
                """,
                unsafe_allow_html=True,
            )
            if stages:
                _render_stage_bar_chart(stages, is_dark=is_dark)
            else:
                st.info("No pipeline stage data available.")

    with chart_right:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="sg-chart-header">
                    <span class="sg-chart-title">{_svg_icon("pie-chart", 17)}Lead Status Breakdown</span>
                    <span class="sg-tag-pill">{len(leads)} total</span>
                </div>
                <div class="sg-chart-sub">Share of workspace leads by lifecycle stage</div>
                """,
                unsafe_allow_html=True,
            )
            _render_status_donut_chart(leads, is_dark=is_dark)

    trend_left, ind_right = st.columns([1.15, 1.0], gap="medium")
    with trend_left:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="sg-chart-header">
                    <span class="sg-chart-title">{_svg_icon("trend", 17)}Lead Intake Trend</span>
                    <span class="sg-tag-pill">Recent cohorts</span>
                </div>
                <div class="sg-chart-sub">New leads created by date across workspace history</div>
                """,
                unsafe_allow_html=True,
            )
            _render_lead_trend_chart(leads, is_dark=is_dark)

    with ind_right:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="sg-chart-header">
                    <span class="sg-chart-title">{_svg_icon("building", 17)}Top Industries</span>
                    <span class="sg-tag-pill">Top 6 segments</span>
                </div>
                <div class="sg-chart-sub">Highest-volume prospect verticals in pipeline</div>
                """,
                unsafe_allow_html=True,
            )
            _render_industries_chart(leads, is_dark=is_dark)

    st.markdown("## Pipeline Board")
    if not stages:
        st.info("No pipeline stages available yet.")
    else:
        stage_cols = st.columns(len(stages), gap="small")
        for col, stage in zip(stage_cols, stages):
            with col:
                val_summary = (
                    _format_currency_compact(stage["total_value"])
                    if stage["total_value"] > 0
                    else "No deal value"
                )
                st.markdown(
                    f"""
                    <div class="sg-stage-card">
                        <div class="sg-stage-title">
                            <span>{html.escape(stage['label'])}</span>
                            <span class="sg-tag-pill">{stage['count']}</span>
                        </div>
                        <div class="sg-stage-meta">{html.escape(val_summary)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                for card in stage.get("leads", [])[:5]:
                    if st.button(
                        _compact_pipeline_label(card),
                        key=f"pipe_{stage['stage']}_{card['lead_id']}",
                        icon=":material/arrow_forward:",
                        use_container_width=True,
                    ):
                        _jump_to_lead(card["lead_id"], "Leads", return_page="Dashboard")
                        st.rerun()

    left_col, right_col = st.columns([1.35, 1.0], gap="large")
    with left_col:
        st.markdown("## Follow-up Recommendations")
        recs = summary.get("follow_up_recommendations", [])
        if not recs:
            st.info("No follow-up recommendations right now.")
        else:
            for rec in recs[:6]:
                prio_cls = _priority_badge_class(str(rec["priority"]))
                rec_card_col, rec_btn_col = st.columns([3.3, 1.0], gap="small")
                rec_card_col.markdown(
                    f"""
                    <div class="sg-card">
                        <div class="sg-card-row">
                            <span class="sg-card-title">{html.escape(rec['company_name'])}</span>
                            <span class="sg-prio-badge {prio_cls}">{html.escape(rec['priority'])}</span>
                        </div>
                        <div class="sg-card-desc" style="color:var(--sg-ink);font-weight:500;">{html.escape(rec['title'])}</div>
                        <div class="sg-card-desc">{html.escape(rec['suggested_action'])}</div>
                        <div class="sg-card-meta">
                            <span class="sg-meta-item">{_svg_icon("target", 13)}{html.escape(rec['reason'])}</span>
                            <span class="sg-meta-item">{_svg_icon("channel", 13)}{html.escape(rec['recommended_channel'])}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                with rec_btn_col:
                    if st.button(
                        "Open",
                        key=f"rec_open_{rec['lead_id']}",
                        icon=":material/open_in_new:",
                        use_container_width=True,
                    ):
                        _jump_to_lead(rec["lead_id"], "Leads", return_page="Dashboard")
                        st.rerun()

    with right_col:
        st.markdown("## Recent Automation Activity")
        items = summary.get("recent_automation_activity", [])
        if not items:
            st.info("No automation activity recorded yet.")
        else:
            for item in items[:8]:
                rel = _format_relative_time(item["timestamp"])
                st.markdown(
                    f"""
                    <div class="sg-card sg-card-compact">
                        <div class="sg-card-row">
                            <span class="sg-card-title" style="display:inline-flex;align-items:center;gap:0.35rem;">
                                {_svg_icon("activity", 14)}{html.escape(item['title'])}
                            </span>
                            <span class="sg-score-note">{html.escape(rel)}</span>
                        </div>
                        <div class="sg-card-desc">{html.escape(item['description'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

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
