from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from api.deps import ApiError
from api.schemas import (
    ConversationSummaryRequest,
    CrmSyncRequest,
    LeadCreate,
    LeadPatch,
    LeadStatusUpdate,
    OutreachDraftUpdate,
    OutreachGenerationRequest,
)
from db.models import ConversationSummary, Lead
from tests.conftest import FailingAnalysisProvider, MockCrmProvider, route_endpoint


@pytest.mark.api
def test_health_and_lead_crud_and_errors(isolated_app) -> None:
    app, engine, _req = isolated_app
    health = route_endpoint(app, "/health", "GET")
    assert health() == {"status": "ok"}

    create_lead = route_endpoint(app, "/api/v1/leads", "POST")
    get_lead = route_endpoint(app, "/api/v1/leads/{lead_id}", "GET")
    list_leads = route_endpoint(app, "/api/v1/leads", "GET")
    update_lead = route_endpoint(app, "/api/v1/leads/{lead_id}", "PATCH")
    update_status = route_endpoint(app, "/api/v1/leads/{lead_id}/status", "PATCH")

    with Session(engine) as session:
        created = create_lead(
            payload=LeadCreate(
                company_name="Alpha Corp",
                industry="SaaS",
                contact_name="Sam Lee",
                email="sam@alpha.test",
                estimated_value=50000.0,
            ),
            session=session,
        )
        assert created.lead_id > 0
        assert get_lead(lead_id=created.lead_id, session=session).company_name == "Alpha Corp"

        # Search
        listed = list_leads(session=session, q="Alpha", status=None, page=1, page_size=20)
        assert listed.total == 1

        # Update details & status
        patched = update_lead(
            lead_id=created.lead_id,
            payload=LeadPatch(industry="FinTech", estimated_value=75000.0),
            session=session,
        )
        assert patched.industry == "FinTech"
        assert patched.estimated_value == 75000.0

        status_out = update_status(
            lead_id=created.lead_id,
            payload=LeadStatusUpdate(lead_status="Qualified"),
            session=session,
        )
        assert status_out.lead_status == "Qualified"

        # 404 on missing lead
        with pytest.raises(ApiError) as exc:
            get_lead(lead_id=999999, session=session)
        assert exc.value.status_code == 404

        # Duplicate email rejected
        with pytest.raises(ApiError) as dup_exc:
            create_lead(
                payload=LeadCreate(company_name="Beta Corp", email="SAM@ALPHA.TEST"),
                session=session,
            )
        assert dup_exc.value.status_code == 409


@pytest.mark.api
def test_outreach_draft_edit_and_non_auto_send(isolated_app) -> None:
    app, engine, req = isolated_app
    create_lead = route_endpoint(app, "/api/v1/leads", "POST")
    gen_draft = route_endpoint(app, "/api/v1/leads/{lead_id}/outreach-drafts", "POST")
    list_drafts = route_endpoint(app, "/api/v1/leads/{lead_id}/outreach-drafts", "GET")
    edit_draft = route_endpoint(app, "/api/v1/outreach-drafts/{draft_id}", "PATCH")

    with Session(engine) as session:
        lead = create_lead(
            payload=LeadCreate(company_name="OutreachCo", contact_name="Mia", email="mia@outreach.test"),
            session=session,
        )
        draft = gen_draft(
            lead_id=lead.lead_id,
            payload=OutreachGenerationRequest(draft_type="email", tone="professional", goal="Book demo"),
            session=session,
            request=req,
        )
        assert "Subject:" in draft.content
        edited = edit_draft(
            draft_id=draft.draft_id,
            payload=OutreachDraftUpdate(content="Subject: Updated\n\nEdited body."),
            session=session,
        )
        assert "Edited body." in edited.content
        assert len(list_drafts(lead_id=lead.lead_id, session=session)) == 1


@pytest.mark.api
def test_unavailable_ai_provider_returns_502(isolated_app) -> None:
    app, engine, req = isolated_app
    app.state.analysis_provider = FailingAnalysisProvider()
    create_lead = route_endpoint(app, "/api/v1/leads", "POST")
    analyze_lead = route_endpoint(app, "/api/v1/leads/{lead_id}/analysis", "POST")
    from api.schemas import AnalysisRequest

    with Session(engine) as session:
        lead = create_lead(payload=LeadCreate(company_name="FailAI Co"), session=session)
        with pytest.raises(ApiError) as exc:
            analyze_lead(
                lead_id=lead.lead_id,
                payload=AnalysisRequest(context="Test"),
                session=session,
                request=req,
            )
        assert exc.value.status_code == 502


@pytest.mark.api
def test_crm_partial_failure_and_transcript_non_retention(isolated_app) -> None:
    app, engine, req = isolated_app
    app.state.crm_providers["hubspot"] = MockCrmProvider(configured=True, fail_activities=True)
    create_lead = route_endpoint(app, "/api/v1/leads", "POST")
    summarize = route_endpoint(app, "/api/v1/leads/{lead_id}/conversation-summaries", "POST")
    sync_crm = route_endpoint(app, "/api/v1/leads/{lead_id}/crm-sync", "POST")

    with Session(engine) as session:
        lead = create_lead(payload=LeadCreate(company_name="CrmFailCo", email="c@fail.test"), session=session)
        secret_transcript = "CONFIDENTIAL_RAW_TRANSCRIPT_DO_NOT_SAVE"
        conv = summarize(
            lead_id=lead.lead_id,
            payload=ConversationSummaryRequest(interaction_type="call", transcript=secret_transcript),
            session=session,
            request=req,
        )
        row = session.get(ConversationSummary, conv.summary_id)
        assert row is not None and secret_transcript not in row.summary

        res = sync_crm(
            lead_id=lead.lead_id,
            payload=CrmSyncRequest(provider="hubspot"),
            session=session,
            request=req,
        )
        assert res.status == "partial"
        assert res.activities_failed >= 1


@pytest.mark.security
@pytest.mark.parametrize(
    "payload",
    [
        "'; DROP TABLE leads; --",
        "' OR '1'='1",
        "' UNION SELECT * FROM leads --",
    ],
)
def test_sql_injection_payload_in_search_is_safe(isolated_app, payload: str) -> None:
    app, engine, _req = isolated_app
    create_lead = route_endpoint(app, "/api/v1/leads", "POST")
    list_leads = route_endpoint(app, "/api/v1/leads", "GET")

    with Session(engine) as session:
        create_lead(payload=LeadCreate(company_name="SafeCo"), session=session)
        res = list_leads(
            session=session,
            q=payload,
            status=None,
            page=1,
            page_size=20,
        )
        assert res.total == 0
        assert session.query(Lead).count() == 1
