from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from api.analysis import AnalysisContent, AnalysisProvider
from api.scoring import score_lead
from db.models import Lead


class LeadIntelligenceState(TypedDict, total=False):
    lead: Lead
    context: str | None
    analysis: AnalysisContent
    qualification_score: int | None
    qualification_rationale: str
    qualification_factors: dict[str, int]
    persistence_handoff: dict[str, object]


def build_lead_intelligence_graph(
    provider: AnalysisProvider,
) -> CompiledStateGraph:
    def validate_input(state: LeadIntelligenceState) -> dict[str, object]:
        lead = state.get("lead")
        if not isinstance(lead, Lead) or not lead.company_name.strip():
            raise ValueError("A saved lead with a company name is required.")
        context = state.get("context")
        if context is not None and len(context) > 5000:
            raise ValueError("Analysis context must not exceed 5000 characters.")
        return {}

    def analyze_company(state: LeadIntelligenceState) -> dict[str, object]:
        lead = state["lead"]
        return {"analysis": provider.analyze(lead, state.get("context"))}

    def qualify_lead(state: LeadIntelligenceState) -> dict[str, object]:
        lead = state["lead"]
        analysis = state["analysis"]
        score, rationale, factors = score_lead(
            lead,
            analysis.summary,
            analysis.potential_needs,
            analysis.opportunities,
        )
        return {
            "qualification_score": score,
            "qualification_rationale": rationale,
            "qualification_factors": factors,
        }

    def prepare_persistence_handoff(
        state: LeadIntelligenceState,
    ) -> dict[str, object]:
        analysis = state["analysis"]
        return {
            "persistence_handoff": {
                "lead_id": state["lead"].lead_id,
                "analysis": analysis.model_dump(),
                "qualification": {
                    "score": state["qualification_score"],
                    "rationale": state["qualification_rationale"],
                    "factors": state["qualification_factors"],
                },
            }
        }

    builder = StateGraph(LeadIntelligenceState)
    builder.add_node("validate_input", validate_input)
    builder.add_node("analyze_company", analyze_company)
    builder.add_node("qualify_lead", qualify_lead)
    builder.add_node("prepare_persistence_handoff", prepare_persistence_handoff)
    builder.add_edge(START, "validate_input")
    builder.add_edge("validate_input", "analyze_company")
    builder.add_edge("analyze_company", "qualify_lead")
    builder.add_edge("qualify_lead", "prepare_persistence_handoff")
    builder.add_edge("prepare_persistence_handoff", END)
    return builder.compile()
