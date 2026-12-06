from __future__ import annotations

import time

import pytest
from sqlalchemy.orm import Session

from api.schemas import (
    ActivityCreate,
    AnalysisRequest,
    ConversationSummaryRequest,
    CrmSyncRequest,
    LeadCreate,
    LeadStatusUpdate,
    OutreachGenerationRequest,
)
from tests.conftest import route_endpoint


@pytest.mark.integration
@pytest.mark.performance
def test_end_to_end_workflows_and_performance(isolated_app) -> None:
    app, engine, req = isolated_app
    create_lead = route_endpoint(app, "/api/v1/leads", "POST")
    update_status = route_endpoint(app, "/api/v1/leads/{lead_id}/status", "PATCH")
    analyze_lead = route_endpoint(app, "/api/v1/leads/{lead_id}/analysis", "POST")
    create_score = route_endpoint(app, "/api/v1/leads/{lead_id}/scores", "POST")
    gen_draft = route_endpoint(app, "/api/v1/leads/{lead_id}/outreach-drafts", "POST")
    create_act = route_endpoint(app, "/api/v1/leads/{lead_id}/activities", "POST")
    summarize = route_endpoint(app, "/api/v1/leads/{lead_id}/conversation-summaries", "POST")
    sync_crm = route_endpoint(app, "/api/v1/leads/{lead_id}/crm-sync", "POST")
    get_summary = route_endpoint(app, "/api/v1/analytics/summary", "GET")
    refresh_snap = route_endpoint(app, "/api/v1/analytics/refresh", "POST")

    with Session(engine) as session:
        t0 = time.perf_counter()
        # Workflow A: Lead -> Analysis -> Score -> Outreach
        lead = create_lead(
            payload=LeadCreate(
                company_name="WorkflowCo",
                industry="SaaS",
                contact_name="Taylor",
                email="taylor@workflow.test",
                estimated_value=150000.0,
            ),
            session=session,
        )
        update_status(lead_id=lead.lead_id, payload=LeadStatusUpdate(lead_status="Proposal"), session=session)
        analyze_lead(lead_id=lead.lead_id, payload=AnalysisRequest(context="Cloud"), session=session, request=req)
        score = create_score(lead_id=lead.lead_id, session=session)
        draft = gen_draft(
            lead_id=lead.lead_id,
            payload=OutreachGenerationRequest(draft_type="email", tone="professional", goal="Demo"),
            session=session,
            request=req,
        )
        assert 0 <= score.score <= 100
        assert score.score == 68
        assert "Subject:" in draft.content

        # Workflow B: Conversation Intelligence + Activity
        create_act(lead_id=lead.lead_id, payload=ActivityCreate(activity_type="call", details="Intro"), session=session)
        conv = summarize(
            lead_id=lead.lead_id,
            payload=ConversationSummaryRequest(interaction_type="meeting", transcript="Discussed Q1 rollout."),
            session=session,
            request=req,
        )
        assert len(conv.action_items) >= 1

        # Workflow C: CRM Sync
        crm = sync_crm(
            lead_id=lead.lead_id,
            payload=CrmSyncRequest(provider="salesforce", deal_id="sf-deal-1"),
            session=session,
            request=req,
        )
        assert crm.status == "succeeded"

        # Workflow D & E: Dashboard Analytics & Cross-Module Consistency
        t_dash0 = time.perf_counter()
        summary = get_summary(session=session, period="all_time", persist=False)
        t_dash1 = time.perf_counter()
        assert summary.kpis.total_leads == 1
        assert summary.kpis.pipeline_value == 150000.0
        snap = refresh_snap(session=session, period="all_time")
        assert snap.analytics_id is not None

        total_ms = (time.perf_counter() - t0) * 1000
        dash_ms = (t_dash1 - t_dash0) * 1000
        assert dash_ms < 2000
        assert total_ms < 5000
