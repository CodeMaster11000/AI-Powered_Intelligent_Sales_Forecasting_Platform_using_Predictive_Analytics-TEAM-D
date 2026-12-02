# Lead Intelligence LangGraph Design

## Purpose and boundaries

The graph coordinates analysis of one saved lead. It accepts a loaded `Lead`
and optional user-supplied context; the API owns lead lookup, request
validation, persistence transactions, and HTTP error mapping. The graph does
not perform web research, send outreach, change lead status, or make a final
qualification decision.

## State and flow

`api/agent_graph.py` defines a typed state containing the lead, context,
validated analysis, qualification result, and a persistence hand-off payload.
The graph follows these nodes in order:

1. **Validate input** — require a saved lead and a context within the API limit.
2. **Analyze company** — invoke the configured `AnalysisProvider`; preserve
   explicit provider/configuration failures.
3. **Qualify lead** — derive a transparent estimate and rationale from
   available evidence.
4. **Prepare persistence hand-off** — return the lead-associated result for the
   API to save transactionally. This node performs no database writes.

The architecture is shown in [langgraph-architecture.mmd](./langgraph-architecture.mmd).

## Provider and model configuration

The API constructs the provider from `OLLAMA_BASE_URL` and `OLLAMA_MODEL`.
`build_lead_intelligence_graph` receives that provider as a dependency so
provider selection remains outside the graph and can be replaced in tests.
The default provider/model are provisional; see
[requirements-and-limits.md](./requirements-and-limits.md).

## Failures, persistence, and human review

Provider errors propagate to the API boundary, where they become explicit
error responses. The graph has no silent fallback and does not create
success-shaped results after a failure. The persistence hand-off is committed
only by the API after successful analysis. A missing evidence score remains
absent rather than being inferred from unsupported facts.

All generated information is an estimate until a human verifies it. The graph
never approves or sends a recommendation; sales users remain responsible for
review before acting.
