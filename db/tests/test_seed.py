from __future__ import annotations

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from api.schemas import ActivityOut
from db.database import create_database_engine
from db.models import (
    Activity,
    Base,
    CompanyInsight,
    ConversationSummary,
    Lead,
    LeadScore,
    OutreachDraft,
)
from db.seed import SAMPLE_LEADS, ensure_local_database, seed_leads


def test_seed_database_allows_only_compose_dev_postgres() -> None:
    ensure_local_database(
        "postgresql+psycopg://user:password@postgres:5432/salesgenie_dev"
    )

    with pytest.raises(ValueError):
        ensure_local_database(
            "postgresql+psycopg://user:password@postgres:5432/salesgenie_prod"
        )
    with pytest.raises(ValueError):
        ensure_local_database(
            "postgresql+psycopg://user:password@db.example.test:5432/salesgenie_dev"
        )


def test_seed_populates_related_tables_and_is_idempotent() -> None:
    engine = create_database_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    try:
        with Session(engine) as session:
            session.add(
                Lead(
                    company_name="Northstar Analytics",
                    industry="Software",
                    contact_name="Casey Morgan",
                    email="casey.morgan@example.test",
                    phone="+1-555-0101",
                    lead_status="New",
                )
            )
            session.commit()

            with session.begin():
                inserted = seed_leads(session)

            assert inserted["leads"] == len(SAMPLE_LEADS) - 1
            assert inserted["company_insights"] == len(SAMPLE_LEADS)
            assert inserted["outreach_drafts"] == len(SAMPLE_LEADS)
            assert inserted["activities"] == len(SAMPLE_LEADS)
            assert inserted["conversation_summaries"] == len(SAMPLE_LEADS)
            assert inserted["lead_scores"] == len(SAMPLE_LEADS) * 2
            existing_seed_lead = session.scalar(
                select(Lead).where(
                    Lead.email == "casey.morgan@example.test"
                )
            )
            assert existing_seed_lead is not None
            assert existing_seed_lead.estimated_value == 24000

            expected_counts = {
                Lead: len(SAMPLE_LEADS),
                CompanyInsight: len(SAMPLE_LEADS),
                OutreachDraft: len(SAMPLE_LEADS),
                Activity: len(SAMPLE_LEADS),
                ConversationSummary: len(SAMPLE_LEADS),
            }
            for model, expected in expected_counts.items():
                assert session.scalar(select(func.count()).select_from(model)) == expected

            activities = session.scalars(select(Activity)).all()
            assert len(activities) == len(SAMPLE_LEADS)
            for activity in activities:
                output = ActivityOut.model_validate(activity)
                assert output.details["synthetic"] == "true"

            assert (
                session.scalar(
                    select(func.count())
                    .select_from(LeadScore)
                    .where(LeadScore.recommendation.is_not(None))
                )
                == len(SAMPLE_LEADS)
            )
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(CompanyInsight)
                    .where(
                        CompanyInsight.qualification_score.is_not(None),
                        CompanyInsight.qualification_rationale.is_not(None),
                    )
                )
                == len(SAMPLE_LEADS)
            )

            for activity in activities:
                activity.details = {**activity.details, "synthetic": True}
            session.commit()
            with session.begin():
                inserted_again = seed_leads(session)
            assert all(count == 0 for count in inserted_again.values())

            for activity in session.scalars(select(Activity)).all():
                output = ActivityOut.model_validate(activity)
                assert output.details["synthetic"] == "true"

            assert session.scalar(select(func.count()).select_from(Lead)) == len(
                SAMPLE_LEADS
            )
            assert session.scalar(select(func.count()).select_from(LeadScore)) == (
                len(SAMPLE_LEADS) * 2
            )
    finally:
        engine.dispose()
