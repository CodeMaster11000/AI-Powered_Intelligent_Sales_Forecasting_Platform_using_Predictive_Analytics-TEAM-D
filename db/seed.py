from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from api.scoring import score_lead, score_sales_readiness
from db.database import create_database_engine
from db.models import (
    Activity,
    CompanyInsight,
    ConversationSummary,
    Lead,
    LeadScore,
    OutreachDraft,
)


SAMPLE_LEADS = (
    {
        "company_name": "Northstar Analytics",
        "industry": "Software",
        "contact_name": "Casey Morgan",
        "email": "casey.morgan@example.test",
        "phone": "+1-555-0101",
        "lead_status": "New",
        "estimated_value": 24000,
        "need": "reduce manual lead qualification and inconsistent follow-up",
        "opportunity": "explore an automated lead-prioritization workflow",
    },
    {
        "company_name": "Cedar Ridge Manufacturing",
        "industry": "Manufacturing",
        "contact_name": "Taylor Patel",
        "email": "taylor.patel@example.test",
        "phone": "+1-555-0102",
        "lead_status": "Contacted",
        "estimated_value": 38000,
        "need": "bring regional sales pipeline updates into one view",
        "opportunity": "map a shared pipeline and reporting workflow",
    },
    {
        "company_name": "Blue Harbor Consulting",
        "industry": "Professional Services",
        "contact_name": "Riley Chen",
        "email": "riley.chen@example.test",
        "phone": "+1-555-0103",
        "lead_status": "Qualified",
        "estimated_value": 32000,
        "need": "improve handoffs between business development and delivery",
        "opportunity": "review a consistent qualification and handoff process",
    },
    {
        "company_name": "Arbor Peak Logistics",
        "industry": "Logistics",
        "contact_name": "Jordan Ellis",
        "lead_status": "Proposal",
        "estimated_value": 56000,
        "need": "identify sales opportunities across several service regions",
        "opportunity": "evaluate a unified account and territory view",
    },
    {
        "company_name": "LumenPath Health",
        "industry": "Healthcare Technology",
        "contact_name": "Avery Brooks",
        "lead_status": "Qualified",
        "estimated_value": 45000,
        "need": "coordinate follow-ups across a multi-person buying group",
        "opportunity": "map stakeholder ownership and next steps",
    },
    {
        "company_name": "Atlas Forge Manufacturing",
        "industry": "Industrial Manufacturing",
        "contact_name": "Quinn Rivera",
        "lead_status": "Won",
        "estimated_value": 72000,
        "need": "standardize visibility into long-cycle equipment opportunities",
        "opportunity": "plan a repeatable account review workflow",
    },
    {
        "company_name": "BrightField Learning",
        "industry": "Education Technology",
        "contact_name": "Morgan Hayes",
        "lead_status": "Contacted",
        "estimated_value": 21000,
        "need": "organize inbound school and district inquiries",
        "opportunity": "review lead routing and follow-up ownership",
    },
    {
        "company_name": "Meridian Retail Group",
        "industry": "Retail",
        "contact_name": "Cameron Price",
        "lead_status": "Proposal",
        "estimated_value": 41000,
        "need": "compare pipeline performance across retail regions",
        "opportunity": "evaluate regional pipeline reporting",
    },
    {
        "company_name": "ClearWater Energy",
        "industry": "Energy",
        "contact_name": "Drew Bennett",
        "lead_status": "New",
        "estimated_value": 63000,
        "need": "capture follow-up context for extended project evaluations",
        "opportunity": "explore account-history and reminder workflows",
    },
    {
        "company_name": "Redwood Financial Tech",
        "industry": "Financial Technology",
        "contact_name": "Skyler James",
        "lead_status": "Qualified",
        "estimated_value": 52000,
        "need": "make qualification criteria more consistent across teams",
        "opportunity": "align on shared qualification signals and scorecards",
    },
    {
        "company_name": "SummitView Construction",
        "industry": "Construction",
        "contact_name": "Reese Campbell",
        "lead_status": "Lost",
        "estimated_value": 29000,
        "need": "track bid-stage conversations across project stakeholders",
        "opportunity": "revisit project-stage tracking in a future evaluation",
    },
    {
        "company_name": "BlueCove Travel",
        "industry": "Travel",
        "contact_name": "Parker Nguyen",
        "lead_status": "Contacted",
        "estimated_value": 18000,
        "need": "respond consistently to partner and group-booking inquiries",
        "opportunity": "review inquiry follow-up and partner tracking",
    },
    {
        "company_name": "Everwell Senior Care",
        "industry": "Healthcare Services",
        "contact_name": "Rowan Foster",
        "lead_status": "Proposal",
        "estimated_value": 47000,
        "need": "keep referral relationship activity visible to the team",
        "opportunity": "assess relationship history and referral tracking",
    },
    {
        "company_name": "Ironwood Cybersecurity",
        "industry": "Cybersecurity",
        "contact_name": "Emerson Ward",
        "lead_status": "Qualified",
        "estimated_value": 68000,
        "need": "coordinate discovery notes across technical and commercial teams",
        "opportunity": "evaluate structured discovery and account collaboration",
    },
    {
        "company_name": "OrchardLane Foods",
        "industry": "Food and Beverage",
        "contact_name": "Finley Adams",
        "lead_status": "New",
        "estimated_value": 16000,
        "need": "keep distributor prospect follow-ups from being missed",
        "opportunity": "explore simple distributor lead tracking",
    },
    {
        "company_name": "CloudHarbor Telecom",
        "industry": "Telecommunications",
        "contact_name": "Dakota Perry",
        "lead_status": "Won",
        "estimated_value": 84000,
        "need": "improve coordination for complex enterprise account reviews",
        "opportunity": "plan a shared enterprise account review cadence",
    },
    {
        "company_name": "Trailhead Outdoor",
        "industry": "Consumer Goods",
        "contact_name": "Sage Murphy",
        "lead_status": "Contacted",
        "estimated_value": 22000,
        "need": "organize wholesale account conversations by buying season",
        "opportunity": "review seasonal account planning and reminders",
    },
    {
        "company_name": "Beacon Legal Systems",
        "industry": "Legal Technology",
        "contact_name": "Kendall Flores",
        "lead_status": "Qualified",
        "estimated_value": 36000,
        "need": "maintain clear ownership of evaluation and approval steps",
        "opportunity": "map stakeholders and decision milestones",
    },
    {
        "company_name": "Greenline Mobility",
        "industry": "Transportation",
        "contact_name": "Alexis Howard",
        "lead_status": "Proposal",
        "estimated_value": 59000,
        "need": "compare partnership opportunities across fleet operators",
        "opportunity": "review partner segmentation and pipeline visibility",
    },
    {
        "company_name": "SilverMaple Insurance",
        "industry": "Insurance",
        "contact_name": "Remy Simmons",
        "lead_status": "Lost",
        "estimated_value": 33000,
        "need": "make broker relationship follow-up easier to review",
        "opportunity": "reassess broker engagement tracking in a later cycle",
    },
    {
        "company_name": "NorthBridge Education",
        "industry": "Higher Education",
        "contact_name": "Jamie Russell",
        "lead_status": "Qualified",
        "estimated_value": 27000,
        "need": "coordinate inquiry ownership between central and campus teams",
        "opportunity": "evaluate team-based inquiry routing",
    },
    {
        "company_name": "Solstice Renewables",
        "industry": "Renewable Energy",
        "contact_name": "Charlie Griffin",
        "lead_status": "Won",
        "estimated_value": 91000,
        "need": "keep project partner discussions aligned over long cycles",
        "opportunity": "set up a repeatable partner pipeline review",
    },
    {
        "company_name": "Copperleaf Hospitality",
        "industry": "Hospitality",
        "contact_name": "Robin Diaz",
        "lead_status": "New",
        "estimated_value": 19000,
        "need": "organize group sales inquiries and requested follow-ups",
        "opportunity": "explore inquiry qualification and reminder steps",
    },
    {
        "company_name": "AlpineWorks HR",
        "industry": "Human Resources Technology",
        "contact_name": "Shiloh Barnes",
        "lead_status": "Proposal",
        "estimated_value": 43000,
        "need": "make evaluation progress visible across HR stakeholders",
        "opportunity": "review evaluation milestones and stakeholder notes",
    },
    {
        "company_name": "Harborlight Media",
        "industry": "Media",
        "contact_name": "Elliot Coleman",
        "lead_status": "Contacted",
        "estimated_value": 25000,
        "need": "track sponsorship conversations across campaign cycles",
        "opportunity": "assess campaign-linked account tracking",
    },
    {
        "company_name": "TrueNorth Aerospace",
        "industry": "Aerospace",
        "contact_name": "Marley Jenkins",
        "lead_status": "Lost",
        "estimated_value": 78000,
        "need": "coordinate multiple review steps in long procurement cycles",
        "opportunity": "revisit procurement-stage visibility in a future review",
    },
    {
        "company_name": "Fieldstone Property",
        "industry": "Real Estate",
        "contact_name": "Frankie Long",
        "lead_status": "Qualified",
        "estimated_value": 31000,
        "need": "maintain context across property-owner conversations",
        "opportunity": "evaluate account notes and follow-up scheduling",
    },
    {
        "company_name": "Mosaic Pharma",
        "industry": "Pharmaceuticals",
        "contact_name": "Tatum Patterson",
        "lead_status": "Proposal",
        "estimated_value": 74000,
        "need": "coordinate evaluation updates across business units",
        "opportunity": "review cross-team opportunity tracking",
    },
    {
        "company_name": "UrbanNest Housing",
        "industry": "Housing",
        "contact_name": "Rory Hughes",
        "lead_status": "New",
        "estimated_value": 23000,
        "need": "organize prospective community and partner discussions",
        "opportunity": "explore a shared partner follow-up process",
    },
    {
        "company_name": "VantageFleet Automotive",
        "industry": "Automotive",
        "contact_name": "Sam Ellis",
        "lead_status": "Won",
        "estimated_value": 66000,
        "need": "review dealer group opportunities across multiple locations",
        "opportunity": "plan a consistent dealer account review",
    },
    {
        "company_name": "Kindred Pet Health",
        "industry": "Veterinary Services",
        "contact_name": "Lee Morgan",
        "lead_status": "Qualified",
        "estimated_value": 28000,
        "need": "coordinate clinic group conversations and next steps",
        "opportunity": "map clinic stakeholders and evaluation stages",
    },
    {
        "company_name": "Riverbend Agriculture",
        "industry": "Agriculture",
        "contact_name": "Noel Carter",
        "lead_status": "Lost",
        "estimated_value": 34000,
        "need": "keep seasonal distributor discussions organized",
        "opportunity": "revisit seasonal pipeline planning in a later cycle",
    },
    {
        "company_name": "EchoPoint Events",
        "industry": "Events",
        "contact_name": "Cory Mitchell",
        "lead_status": "Contacted",
        "estimated_value": 17000,
        "need": "follow up consistently with venue and event partners",
        "opportunity": "review partner inquiry tracking",
    },
    {
        "company_name": "Oakstone Public Sector",
        "industry": "Public Sector",
        "contact_name": "Brett Turner",
        "lead_status": "Qualified",
        "estimated_value": 49000,
        "need": "track approvals and stakeholders through procurement stages",
        "opportunity": "evaluate milestone-based opportunity tracking",
    },
    {
        "company_name": "Daybreak Payments",
        "industry": "Payments",
        "contact_name": "Ari Phillips",
        "lead_status": "Won",
        "estimated_value": 81000,
        "need": "coordinate partner onboarding discussions with sales handoffs",
        "opportunity": "plan a partner pipeline-to-onboarding handoff",
    },
)


def ensure_local_database(database_url: str) -> None:
    url = make_url(database_url)
    if url.get_backend_name() == "sqlite":
        return
    if (
        url.get_backend_name() == "postgresql"
        and url.database == "salesgenie_dev"
        and url.host in {"localhost", "127.0.0.1", "::1", "postgres"}
    ):
        return
    raise ValueError(
        "Synthetic seed data is restricted to SQLite or local PostgreSQL "
        "database salesgenie_dev (including the Compose postgres service)."
    )


def seed_leads(session: Session) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    inserted = {
        "leads": 0,
        "company_insights": 0,
        "lead_scores": 0,
        "outreach_drafts": 0,
        "activities": 0,
        "conversation_summaries": 0,
    }

    for index, lead_data in enumerate(SAMPLE_LEADS, start=1):
        lead_values = {
            "company_name": lead_data["company_name"],
            "industry": lead_data["industry"],
            "contact_name": lead_data["contact_name"],
            "email": lead_data.get(
                "email", f"contact-{index:02d}@example.test"
            ),
            "phone": lead_data.get("phone", f"+1-555-{index:04d}"),
            "lead_status": lead_data["lead_status"],
            "estimated_value": lead_data["estimated_value"],
        }
        lead_id = session.scalar(
            select(Lead.lead_id).where(
                func.lower(func.trim(Lead.email))
                == lead_values["email"].lower()
            )
        )
        if lead_id is None:
            lead = Lead(**lead_values)
            session.add(lead)
            session.flush()
            inserted["leads"] += 1
        else:
            lead = session.get(Lead, lead_id)
            if lead is None:
                raise RuntimeError(f"Unable to load seeded lead {lead_id}.")
            if lead.estimated_value is None:
                lead.estimated_value = lead_values["estimated_value"]

        insight = session.scalar(
            select(CompanyInsight)
            .where(CompanyInsight.lead_id == lead.lead_id)
            .order_by(CompanyInsight.created_at.desc(), CompanyInsight.analysis_id.desc())
            .limit(1)
        )
        potential_needs = [
            f"Demo scenario: {lead_data['need']}.",
            "All account details and buying signals in this record are fictional.",
        ]
        opportunities = [
            f"Demo discussion: {lead_data['opportunity']}.",
        ]
        summary = (
            f"Synthetic demo account for {lead.company_name} in {lead.industry}. "
            f"The fictional contact profile highlights {lead_data['need']}. "
            "This is sample content only; it is not verified company research."
        )
        if insight is None:
            qualification_score, qualification_rationale, qualification_factors = (
                score_lead(lead, summary, potential_needs, opportunities)
            )
            insight = CompanyInsight(
                lead_id=lead.lead_id,
                summary=summary,
                potential_needs=potential_needs,
                opportunities=opportunities,
                qualification_score=qualification_score,
                qualification_rationale=qualification_rationale,
            )
            session.add(insight)
            session.flush()
            inserted["company_insights"] += 1

            if qualification_score is not None:
                has_qualification_score = session.scalar(
                    select(LeadScore.score_id).where(
                        LeadScore.lead_id == lead.lead_id,
                        LeadScore.score == qualification_score,
                        LeadScore.rationale == qualification_rationale,
                    )
                )
                if has_qualification_score is None:
                    session.add(
                        LeadScore(
                            lead_id=lead.lead_id,
                            score=qualification_score,
                            rationale=qualification_rationale,
                            factors=qualification_factors,
                        )
                    )
                    inserted["lead_scores"] += 1

        if session.scalar(
            select(OutreachDraft.draft_id)
            .where(OutreachDraft.lead_id == lead.lead_id)
            .limit(1)
        ) is None:
            draft_goal = {
                "New": "learn how your team currently handles this workflow",
                "Contacted": "compare your current approach with this scenario",
                "Qualified": "confirm priorities and agree on a useful next step",
                "Proposal": "review open questions about the proposed approach",
                "Won": "coordinate example onboarding priorities",
                "Lost": "close the loop respectfully and leave room for future discussion",
            }[lead.lead_status]
            session.add(
                OutreachDraft(
                    lead_id=lead.lead_id,
                    draft_type="email",
                    content=(
                        f"Subject: {lead.industry} workflow follow-up\n\n"
                        f"Hi {lead.contact_name},\n\n"
                        f"Our fictional demo notes mention {lead_data['need']}. "
                        f"Would it be useful to {draft_goal}?\n\n"
                        "Best,\n[Your name]\n\n"
                        "Synthetic demo draft - review before use; not sent."
                    ),
                )
            )
            inserted["outreach_drafts"] += 1

        activity = session.scalar(
            select(Activity)
            .where(Activity.lead_id == lead.lead_id)
            .limit(1)
        )
        if activity is None:
            activity_type, activity_note = {
                "New": (
                    "note",
                    "Synthetic demo lead added; no prospect contact is implied.",
                ),
                "Contacted": (
                    "email",
                    "Fictional introductory email recorded for the demo workflow.",
                ),
                "Qualified": (
                    "call",
                    "Fictional discovery call discussed the demo need: "
                    f"{lead_data['need']}.",
                ),
                "Proposal": (
                    "meeting",
                    "Fictional proposal review recorded for the demo workflow.",
                ),
                "Won": (
                    "meeting",
                    "Fictional demo deal marked won; onboarding handoff shown as an example.",
                ),
                "Lost": (
                    "note",
                    "Fictional demo evaluation marked lost; no real prospect decision is implied.",
                ),
            }[lead.lead_status]
            session.add(
                Activity(
                    lead_id=lead.lead_id,
                    activity_type=activity_type,
                    details={"note": activity_note, "synthetic": "true"},
                    occurred_at=now - timedelta(days=(index % 21) + 1),
                    created_at=now,
                )
            )
            inserted["activities"] += 1
        elif (
            activity.details.get("synthetic") is True
            and isinstance(activity.details.get("note"), str)
            and activity.details["note"].startswith(("Synthetic demo ", "Fictional "))
        ):
            activity.details = {**activity.details, "synthetic": "true"}

        if session.scalar(
            select(ConversationSummary.summary_id)
            .where(ConversationSummary.lead_id == lead.lead_id)
            .limit(1)
        ) is None:
            interaction_type = (
                "meeting"
                if lead.lead_status in {"Qualified", "Proposal", "Won"}
                else "call"
            )
            session.add(
                ConversationSummary(
                    lead_id=lead.lead_id,
                    interaction_type=interaction_type,
                    summary=(
                        f"Synthetic demo conversation for {lead.company_name}: "
                        f"the fictional participants discussed {lead_data['need']}. "
                        "No actual customer conversation or commitment is represented."
                    ),
                    key_points=[
                        f"Fictional scenario: {lead_data['need']}.",
                        f"Example opportunity: {lead_data['opportunity']}.",
                    ],
                    action_items=[
                        "Demo-only next step: review the scenario with a representative; "
                        "this is not a customer commitment."
                    ],
                    created_at=now - timedelta(days=index % 14),
                )
            )
            inserted["conversation_summaries"] += 1

        recent_activity_count = session.scalar(
            select(func.count())
            .select_from(Activity)
            .where(
                Activity.lead_id == lead.lead_id,
                Activity.occurred_at >= now - timedelta(days=30),
            )
        ) or 0
        conversation_count = session.scalar(
            select(func.count())
            .select_from(ConversationSummary)
            .where(ConversationSummary.lead_id == lead.lead_id)
        ) or 0
        recommendation_exists = session.scalar(
            select(LeadScore.score_id)
            .where(
                LeadScore.lead_id == lead.lead_id,
                LeadScore.recommendation.is_not(None),
            )
            .limit(1)
        )
        if recommendation_exists is None:
            score, rationale, factors, recommendation = score_sales_readiness(
                lead,
                insight,
                recent_activity_count=recent_activity_count,
                conversation_count=conversation_count,
            )
            session.add(
                LeadScore(
                    lead_id=lead.lead_id,
                    score=score,
                    rationale=rationale,
                    factors=factors,
                    recommendation=recommendation,
                )
            )
            inserted["lead_scores"] += 1

    return inserted


def main() -> None:
    load_dotenv()
    database_url = os.environ.get("DATABASE_URL", "sqlite:///./salesgenie.db")
    ensure_local_database(database_url)
    engine = create_database_engine(database_url)

    with Session(engine) as session, session.begin():
        inserted = seed_leads(session)

    engine.dispose()
    inserted_text = ", ".join(
        f"{count} {table.replace('_', ' ')}"
        for table, count in inserted.items()
        if count
    ) or "no new rows"
    print(f"Synthetic demo seed complete; inserted {inserted_text}.")


if __name__ == "__main__":
    main()
