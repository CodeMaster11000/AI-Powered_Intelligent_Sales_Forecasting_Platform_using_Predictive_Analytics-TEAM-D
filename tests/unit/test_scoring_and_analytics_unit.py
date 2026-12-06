from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from api.analytics import _compute_kpis_for_leads, compute_analytics_summary
from api.scoring import recommend_next_action, score_lead, score_sales_readiness
from db.models import Activity, CompanyInsight, Lead


@pytest.mark.unit
def test_qualification_score_full_and_empty_boundaries() -> None:
    empty_lead = Lead(company_name="Minimal Co")
    score_min, rationale_min, factors_min = score_lead(empty_lead, "", [], [])
    assert score_min is None
    assert "unavailable" in rationale_min.lower()
    assert all(v == 0 for v in factors_min.values())

    full_lead = Lead(
        company_name="Full Co",
        industry="SaaS",
        contact_name="Jane Doe",
        email="jane@full.test",
        phone="+1-555-0100",
    )
    score_max, rationale_max, factors_max = score_lead(
        full_lead, "Summary text", ["Need 1"], ["Opp 1"]
    )
    assert score_max == 100
    assert "Grade A" in rationale_max
    assert sum(factors_max.values()) == 100


@pytest.mark.unit
@pytest.mark.parametrize(
    "status,expected_stage_pts",
    [("New", 0), ("Contacted", 3), ("Qualified", 6), ("Proposal", 8), ("Won", 10), ("Lost", 0)],
)
def test_sales_readiness_all_statuses_and_bounds(status: str, expected_stage_pts: int) -> None:
    lead = Lead(
        company_name="Test Co",
        industry="FinTech",
        contact_name="Alex",
        email="alex@test.co",
        phone="555-1234",
        lead_status=status,
    )
    insight = CompanyInsight(
        lead_id=1,
        summary="Summary",
        potential_needs=["Need"],
        opportunities=["Opp"],
        qualification_score=100,
        qualification_rationale="OK",
    )
    score, rationale, factors, rec = score_sales_readiness(
        lead, insight, recent_activity_count=10, conversation_count=2
    )
    assert 0 <= score <= 100
    assert factors["fit"] == 25
    assert factors["intent"] == 25
    assert factors["decision_readiness"] == 15 + expected_stage_pts
    assert "action" in rec and "timing" in rec and "channel" in rec


@pytest.mark.unit
def test_next_best_action_rules() -> None:
    won = Lead(company_name="WonCo", lead_status="Won", email="a@b.co")
    assert "onboarding" in recommend_next_action(won, recent_activity_count=1, has_needs=True, score_label="high")["action"].lower()

    lost = Lead(company_name="LostCo", lead_status="Lost", email="a@b.co")
    assert "loss debrief" in recommend_next_action(lost, recent_activity_count=1, has_needs=True, score_label="low")["action"].lower()

    no_contact = Lead(company_name="NoContact", lead_status="New")
    assert "enrichment" in recommend_next_action(no_contact, recent_activity_count=0, has_needs=False, score_label="low")["action"].lower()


@pytest.mark.unit
def test_avg_response_time_skips_backdated_activities_and_empty_db(db_session) -> None:
    empty_summary = compute_analytics_summary(db_session, period="all_time", persist=False)
    assert empty_summary.kpis.total_leads == 0
    assert empty_summary.kpis.conversion_rate == 0.0
    assert empty_summary.kpis.avg_response_time_hours is None
    assert empty_summary.kpis.avg_sales_cycle_days is None

    now = datetime.now(timezone.utc)
    lead = Lead(company_name="BackdateCo", created_at=now, updated_at=now)
    total, active, won, lost, conv, pipe, valued, resp, cycle = _compute_kpis_for_leads(
        [lead], {lead.lead_id: now - timedelta(hours=5)}
    )
    assert resp is None
