from __future__ import annotations

import html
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
    clear_lead_filters,
    render_page_header,
    render_saved_analysis,
    select_dashboard_lead,
    set_navigation,
)
from ui.pages.outreach import _extract_activity_file_note


def render_add_lead() -> None:
    render_page_header(
        "Pipeline",
        "Add Lead",
        "Create a prospect profile with optional deal value to track its sales journey.",
        icon_name="user-plus",
    )
    form_col, guide_col = st.columns([1.65, 1], gap="large")
    with form_col:
        with st.container(border=True):
            st.markdown("## Prospect profile")
            st.caption("Fill in known company and stakeholder details below.")
            with st.form("add_lead_form", clear_on_submit=True):
                st.markdown("**Company & segment**")
                r1_left, r1_right = st.columns(2)
                company_name = r1_left.text_input(
                    "Company name *", placeholder="e.g. Apex Cloud Systems"
                )
                industry = r1_right.text_input(
                    "Industry", placeholder="e.g. Enterprise Software"
                )

                st.markdown("**Primary contact & stage**")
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
                    "Add lead",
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
        st.markdown(
            """
            <div class="sg-detail-box">
                <div class="sg-detail-label">Lead Intelligence</div>
                <div class="sg-detail-value" style="margin-bottom:0.4rem;">Evidence-based company analysis</div>
                <div class="sg-detail-sub">
                    Analysis uses saved lead fields and context you provide.
                    Generated insights are estimates, not independently verified facts.
                </div>
            </div>
            <div class="sg-detail-box">
                <div class="sg-detail-label">Data Quality Tips</div>
                <div class="sg-detail-sub">
                    • <strong>Company name</strong> is required.<br>
                    • Add estimated deal value to populate Dashboard pipeline totals.<br>
                    • Verify generated insights before acting on them.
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
    )
    st.caption(
        "UTF-8 CSV. Required column: company_name. Optional columns: industry, contact_name, "
        "email, phone, lead_status, estimated_value. Any invalid or duplicate row rolls back the file."
    )
    sample_csv = (
        "company_name,industry,contact_name,email,phone,lead_status,estimated_value\n"
        "Apex Cloud Systems,Enterprise Software,Sarah Johnson,sarah@apexcloud.com,+1-555-0148,New,25000\n"
    )
    st.download_button(
        "Download sample CSV template",
        data=sample_csv,
        file_name="salesgenie-leads-template.csv",
        mime="text/csv",
        icon=":material/download:",
    )
    uploaded = st.file_uploader("Choose a CSV file", type=["csv"])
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
        "Filter your prospect directory, edit deal values, and generate AI company insights.",
        icon_name="users",
    )

    metrics = [("Total leads", len(leads), "total")] + [
        (status, counts[status], status.lower()) for status in STATUSES
    ]
    metric_cards = "".join(
        f'<div class="sg-metric-card sg-metric-{tone}">'
        f'<span class="sg-metric-label"><span class="sg-metric-dot"></span>{label}</span>'
        f'<span class="sg-metric-value">{value}</span>'
        "</div>"
        for label, value, tone in metrics
    )
    st.markdown(
        f'<div class="sg-metrics-grid">{metric_cards}</div>',
        unsafe_allow_html=True,
    )

    filters = st.columns([1.85, 1.25, 1.35], gap="small")
    query = filters[0].text_input(
        "Search", placeholder="Company, contact, email, or industry", key="lead_query"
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
    dir_hdr_left, dir_hdr_right = st.columns([2.4, 1.0], gap="small")
    with dir_hdr_left:
        st.markdown("## Lead directory")
        st.caption(f"Showing {len(filtered_leads)} of {len(leads)} leads")
    with dir_hdr_right:
        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
        st.button(
            "Reset filters",
            icon=":material/filter_alt_off:",
            use_container_width=True,
            on_click=clear_lead_filters,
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

    directory, detail = st.columns([1.22, 1], gap="large")
    with directory:
        with st.container(border=True):
            st.markdown("### All leads")
            st.caption("Select a company to inspect its details and insights.")
            st.markdown("<div class='sg-directory-spacer'></div>", unsafe_allow_html=True)
            header = st.columns([2.1, 1.25, 1.1])
            for column, label in zip(
                header, ("Company", "Contact", "Stage")
            ):
                column.caption(f"**{label}**")

            for lead in visible_leads:
                row = st.columns([2.1, 1.25, 1.1])
                row[0].button(
                    lead["company_name"],
                    key=f"select-lead-{lead['lead_id']}",
                    use_container_width=True,
                    type=(
                        "primary"
                        if lead["lead_id"] == st.session_state["selected_lead_id"]
                        else "secondary"
                    ),
                    on_click=select_dashboard_lead,
                    args=(lead["lead_id"],),
                )
                contact_txt = lead["contact_name"] or "—"
                ind_txt = lead["industry"] or "—"
                row[1].caption(f"**{contact_txt}**\n\n{ind_txt}")
                status_class = lead["lead_status"].lower()
                row[2].markdown(
                    f"<span class='status-pill status-{status_class}'>"
                    f"{lead['lead_status']}</span>",
                    unsafe_allow_html=True,
                )
                row[2].caption(f"#{lead['lead_id']} · {lead['updated_at'][:10]}")
                st.divider()

            previous, page_label, next_page = st.columns([1, 2, 1])
            if previous.button(
                "Previous",
                icon=":material/chevron_left:",
                disabled=page <= 1,
                use_container_width=True,
            ):
                st.session_state["lead_directory_page"] = page - 1
                st.rerun()
            page_label.caption(f"Page {page} of {directory_page_count}")
            if next_page.button(
                "Next",
                icon=":material/chevron_right:",
                disabled=page >= directory_page_count,
                use_container_width=True,
            ):
                st.session_state["lead_directory_page"] = page + 1
                st.rerun()

        with st.container(border=True):
            st.markdown("### Recently updated")
            for lead in sorted(
                leads, key=lambda item: item["updated_at"], reverse=True
            )[:5]:
                st.caption(
                    f"**{lead['company_name']}** · {lead['lead_status']} · "
                    f"{lead['updated_at'][:10]}"
                )

    lead_id = st.session_state["selected_lead_id"]
    try:
        lead = api_request("GET", f"/api/v1/leads/{lead_id}")
    except ApiRequestError as error:
        show_api_error(error)
        return

    with detail:
        with st.container():
            st.markdown(
                f"<div class='sg-card-row' style='margin-bottom:0.25rem;'>"
                f"<h3 style='margin:0;'>{html.escape(lead['company_name'])}</h3>"
                f"<span class='status-pill status-{lead['lead_status'].lower()}'>"
                f"{html.escape(lead['lead_status'])}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
            est_val = lead.get("estimated_value")
            est_txt = f"${est_val:,.0f}" if est_val is not None else "Not set"
            st.caption(
                f"{lead.get('industry') or 'Industry not provided'} · Lead #{lead_id} · Deal value: {est_txt}"
            )
            st.caption(
                f"Contact: **{lead.get('contact_name') or 'Not assigned'}** · "
                f"{lead.get('email') or 'No email'} · {lead.get('phone') or 'No phone'}"
            )

            with st.expander("Edit lead", icon=":material/edit:", expanded=False):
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

            st.markdown("#### Company insights")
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
