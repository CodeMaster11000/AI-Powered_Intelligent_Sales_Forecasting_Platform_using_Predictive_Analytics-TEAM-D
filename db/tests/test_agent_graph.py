from __future__ import annotations

import pytest

from api.agent_graph import build_lead_intelligence_graph
from api.analysis import (
    AnalysisContent,
    AnalysisProviderError,
    ProviderConfigurationError,
)
from db.models import Lead


class StubAnalysisProvider:
    def analyze(self, lead: Lead, context: str | None) -> AnalysisContent:
        return AnalysisContent(
            summary=f"{lead.company_name} is a synthetic test prospect.",
            potential_needs=["Improve reporting"],
            opportunities=["Review reporting workflows"],
        )


class FailingAnalysisProvider:
    def analyze(self, lead: Lead, context: str | None) -> AnalysisContent:
        raise AnalysisProviderError("Provider unavailable.")


def test_graph_returns_lead_linked_analysis_and_persistence_handoff() -> None:
    lead = Lead(lead_id=42, company_name="Synthetic Systems", lead_status="New")
    result = build_lead_intelligence_graph(StubAnalysisProvider()).invoke(
        {"lead": lead, "context": "Synthetic evaluation notes."}
    )

    assert result["persistence_handoff"]["lead_id"] == 42
    assert result["persistence_handoff"]["analysis"]["summary"] == (
        "Synthetic Systems is a synthetic test prospect."
    )
    assert result["persistence_handoff"]["qualification"]["score"] == 45


def test_graph_rejects_context_over_api_limit() -> None:
    lead = Lead(lead_id=42, company_name="Synthetic Systems", lead_status="New")

    with pytest.raises(ValueError, match="5000 characters"):
        build_lead_intelligence_graph(StubAnalysisProvider()).invoke(
            {"lead": lead, "context": "x" * 5001}
        )


def test_graph_propagates_provider_errors_without_fallback() -> None:
    lead = Lead(lead_id=42, company_name="Synthetic Systems", lead_status="New")

    with pytest.raises(AnalysisProviderError, match="Provider unavailable"):
        build_lead_intelligence_graph(FailingAnalysisProvider()).invoke(
            {"lead": lead, "context": None}
        )


def test_graph_provider_configuration_errors_remain_explicit() -> None:
    class UnconfiguredProvider:
        def analyze(self, lead: Lead, context: str | None) -> AnalysisContent:
            raise ProviderConfigurationError("Provider is not configured.")

    lead = Lead(lead_id=42, company_name="Synthetic Systems", lead_status="New")

    with pytest.raises(ProviderConfigurationError, match="not configured"):
        build_lead_intelligence_graph(UnconfiguredProvider()).invoke({"lead": lead})
