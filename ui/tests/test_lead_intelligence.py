from __future__ import annotations

from types import SimpleNamespace

import ui.components as components
from ui.client import ApiRequestError


def test_saved_analysis_shows_unscored_estimate_without_zero_score(
    monkeypatch,
) -> None:
    rendered: list[str] = []
    saved = {
        "lead_id": 7,
        "summary": "Only the company name is known.",
        "potential_needs": [],
        "opportunities": [],
        "qualification": {
            "score": None,
            "rationale": "Qualification estimate unavailable: insufficient evidence.",
            "factors": {},
        },
    }
    monkeypatch.setattr(
        components,
        "st",
        SimpleNamespace(
            session_state={"analysis-7": saved},
            markdown=lambda content, **_kwargs: rendered.append(content),
            error=lambda message: rendered.append(message),
        ),
    )

    components.render_saved_analysis(7)

    assert "AI-generated · Unverified" in rendered[0]
    assert "Estimate unavailable" in rendered[0]
    assert "Not enough evidence for a qualification estimate." in rendered[0]
    assert "0/100" not in rendered[0]


def test_empty_analysis_state_uses_api_error_code(monkeypatch) -> None:
    messages: list[str] = []

    def missing_analysis(*_args, **_kwargs):
        raise ApiRequestError("Analysis not found.", code="ANALYSIS_NOT_FOUND")

    monkeypatch.setattr(
        components,
        "st",
        SimpleNamespace(
            session_state={},
            info=messages.append,
            error=messages.append,
        ),
    )
    monkeypatch.setattr(components, "api_request", missing_analysis)

    components.render_saved_analysis(7)

    assert messages == ["No saved company analysis yet."]


def test_provider_failure_is_not_displayed_as_empty_state(monkeypatch) -> None:
    errors: list[str] = []

    def provider_failure(*_args, **_kwargs):
        raise ApiRequestError("The AI provider is unavailable.", code="AI_PROVIDER_ERROR")

    monkeypatch.setattr(
        components,
        "st",
        SimpleNamespace(
            session_state={},
            info=lambda _message: errors.append("unexpected empty state"),
        ),
    )
    monkeypatch.setattr(components, "api_request", provider_failure)
    monkeypatch.setattr(components, "show_api_error", lambda error: errors.append(str(error)))

    components.render_saved_analysis(7)

    assert errors == ["The AI provider is unavailable."]
