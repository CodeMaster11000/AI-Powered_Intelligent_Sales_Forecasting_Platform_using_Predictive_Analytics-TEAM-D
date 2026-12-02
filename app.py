from __future__ import annotations

import os

import requests
import streamlit as st
from dotenv import load_dotenv
from PIL import Image

from api.enrichment import get_lead_firmographics


load_dotenv()
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
API_DOCS_URL = os.getenv("API_DOCS_URL", API_BASE_URL).rstrip("/")
REQUEST_TIMEOUT = 10
ANALYSIS_TIMEOUT = 180
STATUSES = ["New", "Contacted", "Qualified", "Proposal", "Won", "Lost"]


class ApiRequestError(Exception):
    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


def api_request(
    method: str,
    path: str,
    *,
    timeout: int = REQUEST_TIMEOUT,
    **kwargs: object,
) -> dict | list:
    try:
        response = requests.request(
            method,
            f"{API_BASE_URL}{path}",
            timeout=timeout,
            **kwargs,
        )
    except requests.Timeout as error:
        raise ApiRequestError("The API request timed out. Please retry.") from error
    except requests.ConnectionError as error:
        raise ApiRequestError(
            f"Cannot reach the SalesGenie API at {API_BASE_URL}."
        ) from error
    try:
        body = response.json()
    except ValueError:
        body = {}
    if not response.ok:
        error_body = body.get("error", {}) if isinstance(body, dict) else {}
        if not isinstance(error_body, dict):
            error_body = {}
        message = error_body.get("message", f"API request failed ({response.status_code}).")
        raise ApiRequestError(message, code=error_body.get("code"))
    if not isinstance(body, (dict, list)):
        raise ApiRequestError("The API returned an unexpected response.")
    return body


def show_api_error(error: ApiRequestError) -> None:
    st.error(str(error))


def render_page_header(eyebrow: str, title: str, description: str) -> None:
    st.markdown(
        f"""
        <section class="sg-page-header">
            <div class="sg-page-eyebrow">{eyebrow}</div>
            <h1>{title}</h1>
            <p>{description}</p>
        </section>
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
        id_html = '<span style="font-size:0.75rem; color:#64748b;">No external ID</span>'

    err_html = ""
    if error_code:
        err_msg = (
            "Access token expired — refresh token in .env"
            if error_code == "CRM_AUTH_FAILED"
            else html.escape(error_code)
        )
        err_html = (
            f'<div style="margin-top:0.45rem; background:#fffbeb; border:1px solid #fde68a; '
            f'color:#92400e; border-radius:7px; padding:0.35rem 0.6rem; font-size:0.78rem;">'
            f'⚠️ <strong>{html.escape(error_code)}</strong> · {err_msg}</div>'
        )

    card_html = (
        f'<div class="sg-outreach-card" style="padding:0.8rem 0.95rem; margin-bottom:0.55rem;">'
        f'<div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">'
        f'<strong style="color:#172b43; font-size:0.9rem;">{provider_label} · {entity_label}</strong>'
        f'{badge_html}'
        f'</div>'
        f'<div style="font-size:0.8rem; color:#475569; margin:0.3rem 0 0.45rem 0;">{action_desc}</div>'
        f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">'
        f'{id_html}'
        f'<span style="font-size:0.74rem; color:#64748b;">{ts_html}</span>'
        f'</div>'
        f'{err_html}'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def fetch_all_leads() -> list[dict]:
    first_page = api_request(
        "GET", "/api/v1/leads", params={"page": 1, "page_size": 100}
    )
    leads = first_page["items"]
    page_count = ceil(first_page["total"] / 100)
    for page_number in range(2, page_count + 1):
        page_result = api_request(
            "GET",
            "/api/v1/leads",
            params={"page": page_number, "page_size": 100},
        )
        leads.extend(page_result["items"])
    return leads


def render_add_lead() -> None:
    render_page_header(
        "PIPELINE",
        "Add a lead",
        "Create a prospect profile to start tracking its sales journey.",
    )
    form_col, guide_col = st.columns([1.65, 1], gap="large")
    with form_col:
        with st.container(border=True):
            st.markdown("#### Prospect profile")
            st.caption("Fill in the company and stakeholder details below.")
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
                lead_status = r3_right.selectbox(
                    "Initial stage", STATUSES, index=0
                )

                submitted = st.form_submit_button("Add lead", type="primary")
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
            <div class="sg-detail-box" style="margin-bottom:0.75rem; background:#ffffff; border-color:#d7e0e9; padding:1rem;">
                <div class="sg-detail-label">AUTO-ENRICHMENT ON SAVE</div>
                <div class="sg-detail-value" style="font-size:0.95rem; margin-bottom:0.4rem;">Instant Firmographic Profile</div>
                <div class="sg-detail-sub" style="line-height:1.5;">
                    Once saved, SalesGenie automatically attaches industry-aligned
                    <strong>Company Size</strong>, <strong>Annual Revenue</strong>,
                    <strong>Location</strong>, <strong>Funding Stage</strong>, and
                    <strong>Tech Stack</strong> ready for AI analysis.
                </div>
            </div>
            <div class="sg-detail-box" style="background:#f8fafc; border-color:#d7e0e9; padding:1rem;">
                <div class="sg-detail-label">DATA QUALITY TIPS</div>
                <div class="sg-detail-sub" style="line-height:1.55;">
                    • <strong>Company name</strong> is required and must be unique per contact.<br>
                    • Add <strong>Industry</strong> so Ollama generates tailored B2B needs.<br>
                    • Include <strong>Email &amp; Phone</strong> for full readiness scoring and CRM sync.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_import() -> None:
    render_page_header(
        "PIPELINE",
        "Import leads",
        "Bring prospects into SalesGenie with a validated, all-or-nothing CSV import.",
    )
    st.caption(
        "UTF-8 CSV. Required column: company_name. Import is all-or-nothing: "
        "any invalid or duplicate row rejects the whole file."
    )
    uploaded = st.file_uploader("Choose a CSV file", type=["csv"])
    if uploaded and st.button("Import CSV", type="primary"):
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


def clear_lead_filters() -> None:
    st.session_state["lead_query"] = ""
    st.session_state["lead_status_filter"] = "All statuses"
    st.session_state["lead_industry_filter"] = "All industries"
    st.session_state["lead_directory_page"] = 1


def select_dashboard_lead(lead_id: int) -> None:
    st.session_state["selected_lead_id"] = lead_id


def render_leads() -> None:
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
    st.markdown(
        f"""
        <section class="sg-pipeline-hero">
            <div class="sg-hero-copy">
                <div class="sg-hero-eyebrow">SALES PIPELINE · LIVE WORKSPACE</div>
                <h1>Keep every opportunity moving.</h1>
                <p>Review your prospects, spot follow-ups, and turn company insights into your next action.</p>
                <div class="sg-hero-api">API connected · <a href="{API_DOCS_URL}/docs" target="_blank">View API docs</a></div>
            </div>
            <div class="sg-hero-stats">
                <div><span>Active pipeline</span><strong>{active_count}</strong><small>leads to follow up</small></div>
                <div><span>Total prospects</span><strong>{len(leads)}</strong><small>in your workspace</small></div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    metrics = [("Total leads", len(leads), "total")] + [
        (status, counts[status], status.lower()) for status in STATUSES
    ]
    metric_cards = "".join(
        f'<div class="sg-metric-card sg-metric-{tone}">'
        f'<span class="sg-metric-label">{label}</span>'
        f'<span class="sg-metric-value">{value}</span>'
        "</div>"
        for label, value, tone in metrics
    )
    st.markdown(
        f'<div class="sg-metrics-grid">{metric_cards}</div>',
        unsafe_allow_html=True,
    )

    filters = st.columns([2.5, 1.15, 1.35, 0.75])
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
    filters[3].button(
        "Clear filters",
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
    st.markdown("### Lead directory")
    st.caption(f"Showing {len(filtered_leads)} of {len(leads)} leads")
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

    directory, detail = st.columns([1.25, 1], gap="large")
    with directory:
        with st.container(border=True):
            st.markdown("#### All leads")
            st.caption("Select a company to inspect its details and insights.")
            st.markdown("<div class='sg-directory-spacer'></div>", unsafe_allow_html=True)
            header = st.columns([0.45, 2.1, 1.15, 1.05, 0.9, 0.85])
            for column, label in zip(
                header, ("ID", "Company", "Contact", "Industry", "Status", "Updated")
            ):
                column.caption(f"**{label}**")

            for lead in visible_leads:
                row = st.columns([0.45, 2.1, 1.15, 1.05, 0.9, 0.85])
                row[0].caption(f"#{lead['lead_id']}")
                row[1].button(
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
                row[2].caption(lead["contact_name"] or "—")
                row[3].caption(lead["industry"] or "—")
                status_class = lead["lead_status"].lower()
                row[4].markdown(
                    f"<span class='status-pill status-{status_class}'>"
                    f"{lead['lead_status']}</span>",
                    unsafe_allow_html=True,
                )
                row[5].caption(lead["updated_at"][:10])
                st.divider()

            previous, page_label, next_page = st.columns([1, 2, 1])
            if previous.button(
                "Previous", disabled=page <= 1, use_container_width=True
            ):
                st.session_state["lead_directory_page"] = page - 1
                st.rerun()
            page_label.caption(f"Page {page} of {directory_page_count}")
            if next_page.button(
                "Next",
                disabled=page >= directory_page_count,
                use_container_width=True,
            ):
                st.session_state["lead_directory_page"] = page + 1
                st.rerun()

        with st.container(border=True):
            st.markdown("#### Recently updated")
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
        with st.container(border=True):
            firmographics = get_lead_firmographics(
                lead_id, lead.get("industry"), lead.get("email")
            )
            title, status_column = st.columns([3, 1])
            title.markdown(f"#### {lead['company_name']}")
            status_column.markdown(
                f"<span class='status-pill status-{lead['lead_status'].lower()}'>"
                f"{lead['lead_status']}</span>",
                unsafe_allow_html=True,
            )
            st.caption(
                f"{lead['industry'] or 'General Enterprise'} · {firmographics['funding_stage']} · "
                f"Lead #{lead_id} · {firmographics['lead_source']}"
            )
            st.caption(
                f"Contact: **{lead.get('contact_name') or 'Not assigned'}** · "
                f"{lead.get('email') or 'No email'} · {lead.get('phone') or 'No phone'}"
            )

            size_html = html.escape(firmographics["company_size"])
            rev_html = html.escape(firmographics["annual_revenue"])
            loc_html = html.escape(firmographics["location"])
            stage_html = html.escape(firmographics["funding_stage"])
            stack_html = "".join(
                f'<span class="sg-tag-pill">{html.escape(tech)}</span>'
                for tech in firmographics["tech_stack"]
            )

            st.markdown(
                f"""
                <div class="sg-detail-grid">
                    <div class="sg-detail-box">
                        <div class="sg-detail-label">COMPANY SIZE</div>
                        <div class="sg-detail-value">{size_html}</div>
                    </div>
                    <div class="sg-detail-box">
                        <div class="sg-detail-label">ANNUAL REVENUE</div>
                        <div class="sg-detail-value">{rev_html}</div>
                    </div>
                    <div class="sg-detail-box">
                        <div class="sg-detail-label">LOCATION</div>
                        <div class="sg-detail-value">{loc_html}</div>
                    </div>
                    <div class="sg-detail-box">
                        <div class="sg-detail-label">FUNDING STAGE</div>
                        <div class="sg-detail-value">{stage_html}</div>
                    </div>
                </div>
                <div class="sg-tags-box">
                    <div class="sg-detail-label">TECHNOLOGY STACK</div>
                    <div class="sg-tags-row">{stack_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander("Edit lead", expanded=False):
                with st.form(f"update-lead-{lead_id}"):
                    c1, c2 = st.columns(2)
                    company_name = c1.text_input("Company", value=lead["company_name"])
                    industry = c2.text_input("Industry", value=lead["industry"] or "")
                    contact_name = c1.text_input("Contact", value=lead["contact_name"] or "")
                    email = c2.text_input("Email", value=lead["email"] or "")
                    phone = c1.text_input("Phone", value=lead["phone"] or "")
                    new_status = c2.selectbox(
                        "Lifecycle status",
                        STATUSES,
                        index=STATUSES.index(lead["lead_status"]),
                    )
                    save = st.form_submit_button("Save changes", type="primary")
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

            st.markdown("##### Company insights")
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
            if st.button("Analyze company", type="primary", key=f"analyze-{lead_id}"):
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
            f'{title_html}'
            f'<div class="sg-intel-desc">{html.escape(desc)}</div>'
            f'</div>'
        )
    return "".join(cards)


from ui.pages.conversations import render_conversations
from ui.pages.dashboard import render_dashboard
from ui.pages.leads import render_add_lead, render_import, render_leads
from ui.pages.outreach import render_outreach
from ui.styles import load_app_css


def main() -> None:
    st.set_page_config(
        page_title="SalesGenie AI",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(load_app_css(), unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sg-brandbar">
            <div class="sg-brand-mark">SG</div>
            <div>
                <div class="sg-brand-name">SalesGenie AI</div>
                <div class="sg-brand-subtitle">LEAD INTELLIGENCE WORKSPACE</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if "_pending_navigation" in st.session_state:
        st.session_state["navigation"] = st.session_state.pop("_pending_navigation")
    page = st.radio(
        "Workspace navigation",
        ["Leads", "Add Lead", "Import CSV", "Outreach", "Conversations", "Dashboard"],
        horizontal=True,
        label_visibility="collapsed",
        key="navigation",
    )
    st.caption("Local development workspace · Authentication is not enabled")
    if page == "Leads":
        render_leads()
    elif page == "Add Lead":
        render_add_lead()
    elif page == "Import CSV":
        render_import()
    elif page == "Outreach":
        render_outreach()
    elif page == "Conversations":
        render_conversations()
    else:
        render_dashboard()


if __name__ == "__main__":
    main()
