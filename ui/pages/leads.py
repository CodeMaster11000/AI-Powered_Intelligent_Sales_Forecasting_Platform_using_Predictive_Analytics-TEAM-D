from __future__ import annotations

import csv
import html
import io
from collections import Counter
from math import ceil

import streamlit as st

from ui.client import (
    ANALYSIS_TIMEOUT,
    STATUSES,
    ApiRequestError,
    api_request,
    fetch_all_leads,
    show_api_error,
)
from ui.components import (
    _svg_icon,
    avatar_tone,
    clear_lead_filters,
    lead_initials,
    render_page_header,
    render_saved_analysis,
    select_dashboard_lead,
    set_navigation,
)
from ui.pages.outreach import _extract_activity_file_note


def _build_leads_csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["lead_id", "company_name", "contact_name", "email", "phone", "industry", "lead_status", "estimated_value", "updated_at"]
    )
    for item in rows:
        writer.writerow(
            [
                item.get("lead_id"),
                item.get("company_name") or "",
                item.get("contact_name") or "",
                item.get("email") or "",
                item.get("phone") or "",
                item.get("industry") or "",
                item.get("lead_status") or "",
                item.get("estimated_value") if item.get("estimated_value") is not None else "",
                item.get("updated_at") or "",
            ]
        )
    return buf.getvalue().encode("utf-8")


def render_add_lead() -> None:
    render_page_header(
        "Pipeline",
        "Add Lead",
        "Create a prospect profile with optional deal value to track its sales journey.",
        icon_name="user-plus",
        hero=True,
    )
    form_col, guide_col = st.columns([1.65, 1], gap="large")
    with form_col:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display:flex;align-items:center;gap:0.75rem;padding-bottom:0.75rem;margin-bottom:0.85rem;border-bottom:1px solid var(--sg-hairline);">
                    <div style="width:2.35rem;height:2.35rem;border-radius:10px;background:var(--sg-total-bg);color:var(--sg-primary-hover);border:1px solid var(--sg-total-border);display:grid;place-items:center;flex-shrink:0;">
                        {_svg_icon("note", 17)}
                    </div>
                    <div>
                        <div style="font-family:'Times New Roman',Times,Georgia,serif;font-size:1.35rem;font-weight:700;color:var(--sg-ink);line-height:1.15;">Prospect Profile</div>
                        <div style="font-size:0.86rem;color:var(--sg-ink-muted);margin-top:0.15rem;">Fill in known company and stakeholder details below.</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.form("add_lead_form", clear_on_submit=True):
                st.markdown(
                    "<div style='border-left:3px solid var(--sg-primary);padding-left:0.55rem;font-weight:700;font-size:0.92rem;color:var(--sg-ink);margin-bottom:0.45rem;'>Company & segment</div>",
                    unsafe_allow_html=True,
                )
                r1_left, r1_right = st.columns(2)
                company_name = r1_left.text_input(
                    "Company name *", placeholder="e.g. Apex Cloud Systems"
                )
                industry = r1_right.text_input(
                    "Industry", placeholder="e.g. Enterprise Software"
                )

                st.markdown(
                    "<div style='border-left:3px solid var(--sg-primary);padding-left:0.55rem;font-weight:700;font-size:0.92rem;color:var(--sg-ink);margin:0.5rem 0 0.45rem 0;'>Primary contact & stage</div>",
                    unsafe_allow_html=True,
                )
                r2_left, r2_right = st.columns(2)
                contact_name = r2_left.text_input(
                    "Contact name", placeholder="e.g. Sarah Johnson"
                )
                email = r2_right.text_input(
                    "Email", placeholder="e.g. sarah@apexcloud.com"
                )

                r3_left, r3_right = st.columns(2)
                phone = r3_left.text_input("Phone", placeholder="e.g. +1-555-0148")
                lead_status = r3_right.selectbox("Initial stage", STATUSES, index=0)
                estimated_value = st.number_input(
                    "Estimated deal value (USD, optional)",
                    min_value=0.0,
                    value=None,
                    step=500.0,
                    placeholder="e.g. 25000",
                )

                submitted = st.form_submit_button(
                    "Add Lead",
                    type="primary",
                    icon=":material/person_add:",
                )
            if submitted:
                try:
                    lead = api_request(
                        "POST",
                        "/api/v1/leads",
                        json={
                            "company_name": company_name,
                            "industry": industry or None,
                            "contact_name": contact_name or None,
                            "email": email or None,
                            "phone": phone or None,
                            "lead_status": lead_status,
                            "estimated_value": (
                                float(estimated_value)
                                if estimated_value is not None
                                else None
                            ),
                        },
                    )
                    st.success(
                        f"Added {lead['company_name']} (lead ID {lead['lead_id']})."
                    )
                except ApiRequestError as error:
                    show_api_error(error)

    with guide_col:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display:flex;align-items:flex-start;gap:0.8rem;background:radial-gradient(circle at top right, rgba(16, 185, 129, 0.14), transparent 62%);border-radius:10px;padding:0.2rem;">
                    <div style="width:2.6rem;height:2.6rem;border-radius:12px;background:var(--sg-total-bg);color:var(--sg-primary-hover);border:1px solid var(--sg-total-border);display:grid;place-items:center;flex-shrink:0;">
                        {_svg_icon("sparkles", 18)}
                    </div>
                    <div>
                        <div style="font-size:0.74rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--sg-primary-hover);">LEAD INTELLIGENCE</div>
                        <div style="font-family:'Times New Roman',Times,Georgia,serif;font-size:1.18rem;font-weight:700;color:var(--sg-ink);margin:0.2rem 0 0.35rem 0;">Evidence-based company analysis</div>
                        <div style="font-size:0.875rem;color:var(--sg-ink-muted);line-height:1.5;">
                            Analysis uses saved lead fields and context you provide. Generated insights are estimates, not independently verified facts.
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display:flex;align-items:flex-start;gap:0.8rem;">
                    <div style="width:2.6rem;height:2.6rem;border-radius:12px;background:var(--sg-badge-indigo-bg);color:var(--sg-badge-indigo-ink);border:1px solid var(--sg-badge-indigo-border);display:grid;place-items:center;flex-shrink:0;">
                        {_svg_icon("target", 18)}
                    </div>
                    <div>
                        <div style="font-size:0.74rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--sg-badge-indigo-ink);margin-bottom:0.4rem;">DATA QUALITY TIPS</div>
                        <div style="font-size:0.875rem;color:var(--sg-ink-body);line-height:1.65;">
                            • <strong>Company name</strong> is required.<br>
                            • Add estimated deal value to populate Dashboard pipeline totals.<br>
                            • Verify generated insights before acting on them.
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_import() -> None:
    render_page_header(
        "Bulk Import",
        "Import CSV",
        "Bring prospects into SalesGenie with a validated, all-or-nothing CSV import.",
        icon_name="upload",
        hero=True,
    )
    sample_csv = (
        "company_name,industry,contact_name,email,phone,lead_status,estimated_value\n"
        "Apex Cloud Systems,Enterprise Software,Sarah Johnson,sarah@apexcloud.com,+1-555-0148,New,25000\n"
    )
    with st.container(border=True):
        hdr_l, hdr_r = st.columns([2.6, 1.0], gap="small")
        with hdr_l:
            st.markdown(
                "<div style='border-left:3px solid var(--sg-primary);padding-left:0.6rem;font-family:\"Times New Roman\",Times,Georgia,serif;font-size:1.3rem;font-weight:700;color:var(--sg-ink);'>Upload Your CSV File</div>",
                unsafe_allow_html=True,
            )
            st.caption(
                "UTF-8 CSV. Required column: company_name. Optional columns: industry, contact_name, "
                "email, phone, lead_status, estimated_value. Any invalid or duplicate row rolls back the file."
            )
        with hdr_r:
            st.download_button(
                "Sample CSV template",
                data=sample_csv,
                file_name="salesgenie-leads-template.csv",
                mime="text/csv",
                icon=":material/download:",
                use_container_width=True,
            )
        st.markdown("<div class='sg-import-dropzone'>", unsafe_allow_html=True)
        uploaded = st.file_uploader("Drag and drop your CSV file here", type=["csv"])
        st.markdown("</div>", unsafe_allow_html=True)
        if uploaded and st.button(
            "Import CSV", type="primary", icon=":material/upload_file:"
        ):
            try:
                result = api_request(
                    "POST",
                    "/api/v1/leads/import",
                    files={"file": (uploaded.name, uploaded.getvalue(), "text/csv")},
                )
            except ApiRequestError as error:
                show_api_error(error)
                return
            if result["committed"]:
                st.success(f"Import complete: created {result['created']}.")
            else:
                st.error(
                    f"Nothing imported. Duplicates: {result['duplicates']} · "
                    f"invalid rows: {result['rejected']} · "
                    f"valid rows rolled back: {len(result['rolled_back_rows'])}"
                )
            if result["row_errors"]:
                st.dataframe(result["row_errors"], use_container_width=True, hide_index=True)


def render_leads() -> None:
    if st.session_state.get("_return_page") == "Dashboard":
        if st.button(
            "Back to Dashboard",
            key="back_to_dashboard",
            icon=":material/arrow_back:",
            type="secondary",
        ):
            st.session_state.pop("_return_page", None)
            set_navigation("Dashboard")
            st.rerun()

    try:
        api_request("GET", "/health")
        leads = fetch_all_leads()
    except ApiRequestError as error:
        show_api_error(error)
        return

    counts = Counter(lead["lead_status"] for lead in leads)
    active_count = sum(
        counts[status] for status in ("New", "Contacted", "Qualified", "Proposal")
    )
    render_page_header(
        f"{len(leads)} Prospects · {active_count} Active",
        "Leads",
        "Review and prioritize incoming leads with AI-powered qualification.",
        icon_name="users",
    )

    lead_kpis = [
        (
            "Total Leads",
            str(len(leads)),
            f"{active_count} active in pipeline",
            "users",
            "var(--sg-badge-blue-bg)",
            "var(--sg-badge-blue-ink)",
            "#3B82F6",
        ),
        (
            "New Leads",
            str(counts["New"]),
            "Awaiting initial outreach",
            "user-plus",
            "var(--sg-badge-green-bg)",
            "var(--sg-badge-green-ink)",
            "#10B981",
        ),
        (
            "Qualified & Proposal",
            str(counts["Qualified"] + counts["Proposal"]),
            f"{counts['Qualified']} Qualified · {counts['Proposal']} Proposal",
            "bar-chart",
            "var(--sg-badge-indigo-bg)",
            "var(--sg-badge-indigo-ink)",
            "#8B5CF6",
        ),
        (
            "Closed Won",
            str(counts["Won"]),
            f"{counts['Lost']} Lost deals",
            "check-circle",
            "var(--sg-badge-amber-bg)",
            "var(--sg-badge-amber-ink)",
            "#F59E0B",
        ),
    ]
    kpi_cols = st.columns(4, gap="medium")
    for col, (lbl, val, sub_txt, icon_key, circle_bg, circle_fg, accent_hex) in zip(
        kpi_cols, lead_kpis
    ):
        col.markdown(
            f"""
            <div class="sg-kpi-card" style="position:relative;overflow:hidden;padding:18px 16px 16px;min-height:148px;display:flex;flex-direction:column;justify-content:space-between;border-bottom:3px solid {accent_hex};">
                <svg viewBox="0 0 120 70" preserveAspectRatio="none" aria-hidden="true" style="position:absolute;left:0;top:0;width:96px;height:60px;opacity:0.65;pointer-events:none;">
                    <path d="M0,0 L110,0 Q55,15 0,65 Z" fill="{circle_bg}"/>
                </svg>
                <div style="position:relative;display:flex;align-items:center;gap:0.75rem;margin-bottom:0.45rem;">
                    <div style="width:40px;height:40px;border-radius:999px;background:{circle_bg};color:{circle_fg};display:grid;place-items:center;flex-shrink:0;">
                        {_svg_icon(icon_key, 18)}
                    </div>
                    <div style="min-width:0;text-align:left;">
                        <div class="sg-kpi-label" style="font-size:15px !important;line-height:1.2;white-space:nowrap;">{html.escape(lbl)}</div>
                        <div class="sg-kpi-value" style="font-size:34px !important;line-height:1.1;margin-top:0.1rem;">{html.escape(val)}</div>
                    </div>
                </div>
                <div class="sg-kpi-sub" style="position:relative;font-size:13.5px !important;font-weight:600 !important;justify-content:center;gap:0.35rem;">
                    <span style="color:{circle_fg};display:inline-flex;align-items:center;">{_svg_icon("trend", 14)}</span>
                    <span>{html.escape(sub_txt)}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    stage_tabs = [("All statuses", f"All Leads ({len(leads)})")] + [
        (s, f"{s} ({counts[s]})") for s in STATUSES
    ]
    cur_status_filter = st.session_state.get("lead_status_filter", "All statuses")
    tab_cols = st.columns([1.15, 0.82, 0.96, 0.96, 0.92, 0.78, 0.78, 0.88], gap="small")
    for col, (status_val, tab_label) in zip(tab_cols[:-1], stage_tabs):
        is_sel = cur_status_filter == status_val
        if col.button(
            tab_label,
            key=f"lead_tab_{status_val}",
            type="primary" if is_sel else "secondary",
            use_container_width=True,
        ):
            st.session_state["lead_status_filter"] = status_val
            st.session_state["lead_directory_page"] = 1
            st.rerun()

    filters = st.columns([2.1, 1.0, 1.0, 1.15, 0.75], gap="small")
    query = filters[0].text_input(
        "Search", placeholder="Search leads, companies, contacts or emails...", key="lead_query"
    )
    selected_status = filters[1].selectbox(
        "Status", ["All statuses"] + STATUSES, key="lead_status_filter"
    )
    industries = sorted({lead["industry"] for lead in leads if lead["industry"]})
    industry_options = ["All industries"] + industries
    if st.session_state.get("lead_industry_filter") not in industry_options:
        st.session_state["lead_industry_filter"] = "All industries"
    selected_industry = filters[2].selectbox(
        "Industry", industry_options, key="lead_industry_filter"
    )
    sort_mode = filters[3].selectbox(
        "Sort",
        ["Newest updated", "Company A–Z", "Deal value (high–low)", "Stage"],
        key="lead_sort_mode",
    )
    with filters[4]:
        st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
        st.button(
            "Reset",
            icon=":material/filter_alt_off:",
            use_container_width=True,
            on_click=clear_lead_filters,
        )

    normalized_query = query.strip().casefold()
    filtered_leads = [
        lead
        for lead in leads
        if (selected_status == "All statuses" or lead["lead_status"] == selected_status)
        and (selected_industry == "All industries" or lead["industry"] == selected_industry)
        and (
            not normalized_query
            or any(
                normalized_query in (lead[field] or "").casefold()
                for field in ("company_name", "contact_name", "email", "industry")
            )
        )
    ]

    if sort_mode == "Company A–Z":
        filtered_leads.sort(key=lambda item: (item["company_name"] or "").casefold())
    elif sort_mode == "Deal value (high–low)":
        filtered_leads.sort(
            key=lambda item: (item.get("estimated_value") is not None, item.get("estimated_value") or 0),
            reverse=True,
        )
    elif sort_mode == "Stage":
        stage_order = {name: idx for idx, name in enumerate(STATUSES)}
        filtered_leads.sort(key=lambda item: stage_order.get(item["lead_status"], 99))
    else:
        filtered_leads.sort(key=lambda item: item.get("updated_at") or "", reverse=True)

    tab_cols[-1].download_button(
        "Export",
        data=_build_leads_csv(filtered_leads),
        file_name="salesgenie_leads.csv",
        mime="text/csv",
        icon=":material/download:",
        use_container_width=True,
    )

    if not filtered_leads:
        st.info("No leads match these filters.")
        return

    page_size = 10
    directory_page_count = max(1, ceil(len(filtered_leads) / page_size))
    page = min(st.session_state.get("lead_directory_page", 1), directory_page_count)
    st.session_state["lead_directory_page"] = page
    start = (page - 1) * page_size
    visible_leads = filtered_leads[start : start + page_size]

    selected_ids = {lead["lead_id"] for lead in filtered_leads}
    if st.session_state.get("selected_lead_id") not in selected_ids:
        st.session_state["selected_lead_id"] = visible_leads[0]["lead_id"]

    with st.container(border=True):
        col_widths = [1.85, 1.8, 0.95, 0.9, 1.7, 0.9, 1.15]
        header_cols = st.columns(col_widths, gap="small")
        for col, label in zip(
            header_cols,
            ("Leads", "Company", "Stage", "Deal Value", "Email & Phone", "Updated", "Action"),
        ):
            col.markdown(
                f"<div class='sg-leads-thead'>{html.escape(label)}</div>",
                unsafe_allow_html=True,
            )

        for lead_item in visible_leads:
            lid = lead_item["lead_id"]
            is_selected = lid == st.session_state["selected_lead_id"]
            bg_hex, fg_hex = avatar_tone(lid)
            initials = html.escape(lead_initials(lead_item))
            contact_name = html.escape(lead_item.get("contact_name") or "Unassigned contact")
            company_name = html.escape(lead_item.get("company_name") or "—")
            industry_name = html.escape(lead_item.get("industry") or "Industry not set")
            email_txt = html.escape(lead_item.get("email") or "No email")
            phone_txt = html.escape(lead_item.get("phone") or "No phone")
            status_val = lead_item["lead_status"]
            est_val = lead_item.get("estimated_value")
            val_txt = f"${est_val:,.0f}" if est_val is not None else "—"
            updated_txt = html.escape((lead_item.get("updated_at") or "")[:10])

            row_cols = st.columns(col_widths, gap="small")
            row_cols[0].markdown(
                f"<div class='sg-lead-cell'>"
                f"<div class='sg-lead-avatar' style='background:{bg_hex};color:{fg_hex};'>{initials}</div>"
                f"<div><div class='sg-lead-primary'>{contact_name}</div>"
                f"<div class='sg-lead-secondary'>Lead #{lid}</div></div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            row_cols[1].markdown(
                f"<div style='padding-top:0.15rem;'>"
                f"<div class='sg-lead-primary'>{company_name}</div>"
                f"<div class='sg-lead-secondary'>{industry_name}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            row_cols[2].markdown(
                f"<div style='padding-top:0.4rem;'>"
                f"<span class='status-pill status-{status_val.lower()}'>{html.escape(status_val)}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
            row_cols[3].markdown(
                f"<div style='padding-top:0.45rem;' class='sg-lead-primary'>{html.escape(val_txt)}</div>",
                unsafe_allow_html=True,
            )
            row_cols[4].markdown(
                f"<div style='padding-top:0.15rem;'>"
                f"<div class='sg-lead-secondary' style='color:var(--sg-ink);'>{email_txt}</div>"
                f"<div class='sg-lead-secondary'>{phone_txt}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            row_cols[5].markdown(
                f"<div style='padding-top:0.42rem;display:inline-flex;align-items:center;gap:0.32rem;' class='sg-lead-secondary'>"
                f"{_svg_icon('calendar', 13)}<span>{updated_txt}</span></div>",
                unsafe_allow_html=True,
            )
            row_cols[6].button(
                "Viewing" if is_selected else "View",
                key=f"select-lead-{lid}",
                type="primary" if is_selected else "secondary",
                icon=":material/visibility:" if is_selected else ":material/chevron_right:",
                use_container_width=True,
                on_click=select_dashboard_lead,
                args=(lid,),
            )
            st.markdown("<div class='sg-lead-row-divider'></div>", unsafe_allow_html=True)

        foot_left, foot_prev, foot_page, foot_next = st.columns([2.6, 0.9, 1.0, 0.9], gap="small")
        foot_left.markdown(
            f"<div style='padding-top:0.45rem; font-size:0.84rem; color:var(--sg-ink-muted);'>"
            f"Showing <strong style='color:var(--sg-ink);'>{start + 1}–{start + len(visible_leads)}</strong> "
            f"of {len(filtered_leads)} leads</div>",
            unsafe_allow_html=True,
        )
        if foot_prev.button(
            "Previous",
            icon=":material/chevron_left:",
            disabled=page <= 1,
            use_container_width=True,
        ):
            st.session_state["lead_directory_page"] = page - 1
            st.rerun()
        foot_page.markdown(
            f"<div style='text-align:center; padding-top:0.45rem; font-size:0.82rem; color:var(--sg-ink-muted);'>"
            f"Page {page} of {directory_page_count}</div>",
            unsafe_allow_html=True,
        )
        if foot_next.button(
            "Next",
            icon=":material/chevron_right:",
            disabled=page >= directory_page_count,
            use_container_width=True,
        ):
            st.session_state["lead_directory_page"] = page + 1
            st.rerun()

    lead_id = st.session_state["selected_lead_id"]
    try:
        lead = api_request("GET", f"/api/v1/leads/{lead_id}")
    except ApiRequestError as error:
        show_api_error(error)
        return

    _dot_colors = {
        "New": "#3B82F6",
        "Contacted": "#F59E0B",
        "Qualified": "#10B981",
        "Proposal": "#8B5CF6",
        "Won": "#10B981",
        "Lost": "#F43F5E",
    }

    detail_left, detail_right = st.columns([1.05, 1], gap="large")
    with detail_left:
        with st.container(border=True):
            sel_bg, sel_fg = avatar_tone(lead_id)
            comp_raw = (lead.get("company_name") or "L").strip()
            comp_parts = [p for p in comp_raw.split() if p]
            comp_init = html.escape(
                (comp_parts[0][0] + comp_parts[1][0]).upper()
                if len(comp_parts) >= 2
                else comp_raw[:2].upper()
            )
            est_val = lead.get("estimated_value")
            est_txt = f"${est_val:,.0f}" if est_val is not None else "Not set"
            ind_val = html.escape(lead.get("industry") or "Industry not provided")
            c_name = html.escape(lead.get("contact_name") or "Not assigned")
            c_email = html.escape(lead.get("email") or "No email")
            c_phone = html.escape(lead.get("phone") or "No phone")
            st.markdown(
                f"""
                <div style="display:flex;align-items:flex-start;gap:0.9rem;margin-bottom:0.85rem;">
                    <div style="width:48px;height:48px;border-radius:999px;background:{sel_bg};color:{sel_fg};border:1px solid var(--sg-hairline);display:grid;place-items:center;font-family:'Times New Roman',Times,Georgia,serif;font-size:1.1rem;font-weight:700;flex-shrink:0;">{comp_init}</div>
                    <div style="flex:1;min-width:0;">
                        <div class="sg-card-row" style="margin-bottom:0.25rem;">
                            <h3 style="margin:0;font-family:'Times New Roman',Times,Georgia,serif;font-size:1.35rem;font-weight:700;">{html.escape(lead['company_name'])}</h3>
                            <span class="status-pill status-{lead['lead_status'].lower()}">{html.escape(lead['lead_status'])}</span>
                        </div>
                        <div style="display:flex;align-items:center;gap:0.4rem;flex-wrap:wrap;font-size:12.5px;color:var(--sg-ink-muted);margin-bottom:0.2rem;">
                            {_svg_icon("building", 13)}<span>{ind_val} · Lead #{lead_id} · Deal value: <strong style="color:var(--sg-ink);">{html.escape(est_txt)}</strong></span>
                        </div>
                        <div style="display:flex;align-items:center;gap:0.4rem;flex-wrap:wrap;font-size:12.5px;color:var(--sg-ink-muted);">
                            {_svg_icon("mail", 13)}<span>Contact: <strong style="color:var(--sg-ink);">{c_name}</strong> · {c_email} · {c_phone}</span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander("Edit Lead", icon=":material/edit:", expanded=True):
                with st.form(f"update-lead-{lead_id}"):
                    c1, c2 = st.columns(2)
                    company_name = c1.text_input("Company", value=lead["company_name"])
                    industry = c2.text_input("Industry", value=lead["industry"] or "")
                    contact_name = c1.text_input(
                        "Contact", value=lead["contact_name"] or ""
                    )
                    email = c2.text_input("Email", value=lead["email"] or "")
                    phone = c1.text_input("Phone", value=lead["phone"] or "")
                    new_status = c2.selectbox(
                        "Lifecycle status",
                        STATUSES,
                        index=STATUSES.index(lead["lead_status"]),
                    )
                    estimated_value = st.number_input(
                        "Estimated deal value (USD, optional)",
                        min_value=0.0,
                        value=float(est_val) if est_val is not None else None,
                        step=500.0,
                    )
                    save = st.form_submit_button(
                        "Save changes", type="primary", icon=":material/save:"
                    )
                if save:
                    try:
                        api_request(
                            "PATCH",
                            f"/api/v1/leads/{lead_id}",
                            json={
                                "company_name": company_name,
                                "industry": industry or None,
                                "contact_name": contact_name or None,
                                "email": email or None,
                                "phone": phone or None,
                                "estimated_value": (
                                    float(estimated_value)
                                    if estimated_value is not None
                                    else None
                                ),
                            },
                        )
                        if new_status != lead["lead_status"]:
                            api_request(
                                "PATCH",
                                f"/api/v1/leads/{lead_id}/status",
                                json={"lead_status": new_status},
                            )
                        st.success("Lead changes saved.")
                        st.rerun()
                    except ApiRequestError as error:
                        show_api_error(error)

        with st.container(border=True):
            recent_list = sorted(leads, key=lambda item: item["updated_at"], reverse=True)[:5]
            last_upd = (recent_list[0]["updated_at"][:10] if recent_list else "—")
            st.markdown(
                f"""
                <div class="sg-chart-header" style="margin-bottom:0.55rem;">
                    <span class="sg-chart-title" style="font-size:1.15rem;">{_svg_icon("clock", 16)}Recently updated</span>
                    <span style="display:inline-flex;align-items:center;gap:0.35rem;font-size:12px;color:var(--sg-ink-muted);">
                        <span style="width:7px;height:7px;border-radius:999px;background:#10B981;display:inline-block;"></span>
                        Last updated: {html.escape(last_upd)}
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            for recent in recent_list:
                dot_hex = _dot_colors.get(recent["lead_status"], "#10B981")
                st.markdown(
                    f"""
                    <div style="display:flex;align-items:center;gap:0.55rem;padding:0.4rem 0;border-top:1px solid var(--sg-hairline);font-size:13px;">
                        <span style="width:7px;height:7px;border-radius:999px;background:{dot_hex};flex-shrink:0;"></span>
                        <span style="font-weight:700;color:var(--sg-ink);">{html.escape(recent['company_name'])}</span>
                        <span style="color:var(--sg-ink-muted);">· {html.escape(recent['lead_status'])} · {html.escape(recent['updated_at'][:10])}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with detail_right:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="sg-chart-header" style="margin-bottom:0.65rem;">
                    <span class="sg-chart-title" style="font-size:1.25rem;">
                        <span style="color:var(--sg-badge-indigo-ink);display:inline-flex;">{_svg_icon("sparkles", 18)}</span>
                        Company Insights
                    </span>
                    <span style="display:inline-flex;align-items:center;gap:0.3rem;padding:0.2rem 0.65rem;border-radius:999px;background:var(--sg-badge-indigo-bg);color:var(--sg-badge-indigo-ink);border:1px solid var(--sg-badge-indigo-border);font-size:12px;font-weight:600;">⚡ AI Powered</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            context = st.text_area(
                "Analysis notes",
                placeholder="Optional company or industry context",
                key=f"analysis-context-{lead_id}",
                label_visibility="collapsed",
            )
            analysis_file = st.file_uploader(
                "Import company / industry notes (PDF, image, or text)",
                type=["pdf", "png", "jpg", "jpeg", "webp", "txt", "md"],
                key=f"analysis-file-{lead_id}",
            )
            if st.button(
                "Analyze company",
                type="primary",
                icon=":material/auto_awesome:",
                key=f"analyze-{lead_id}",
            ):
                combined_context = (context or "").strip()
                if analysis_file is not None:
                    file_ctx = _extract_activity_file_note(analysis_file)
                    combined_context = (
                        f"{combined_context}\n{file_ctx}".strip()
                        if combined_context
                        else file_ctx
                    )
                if len(combined_context) > 5000:
                    combined_context = combined_context[:4997] + "..."
                with st.spinner("Generating and saving company insights..."):
                    try:
                        result = api_request(
                            "POST",
                            f"/api/v1/leads/{lead_id}/analysis",
                            json={"context": combined_context or None},
                            timeout=ANALYSIS_TIMEOUT,
                        )
                        st.session_state[f"analysis-{lead_id}"] = result
                    except ApiRequestError as error:
                        show_api_error(error)
            render_saved_analysis(lead_id)
