# AI Requirements and Limits

## Company analysis

Analysis uses the saved lead fields and optional user-supplied company or
industry context. The first release does not promise live web research or
independent verification of supplied information.

The analysis response contains:

- a concise company summary;
- potential needs supported by the available evidence;
- sales opportunities tied to those needs;
- a qualification estimate, rationale, and factor breakdown when the evidence
  supports a meaningful estimate.

Missing evidence must remain explicit. Do not invent company-specific revenue,
headcount, technology, budget, authority, purchasing timelines, or business
needs. Generic industry observations must be labeled as hypotheses rather than
facts about the lead.

## Qualification scope

Qualification is an explainable, rule-based estimate of profile completeness
and evidence available for sales follow-up. It is not a predicted conversion
probability, a guarantee of fit, or a substitute for a salesperson's judgment.
When the lead and supplied context do not provide enough evidence, the score
may be absent; the response must explain why rather than imply certainty.

## Provider and model decisions

The current implementation is configured for a local Ollama provider and reads
`OLLAMA_BASE_URL` and `OLLAMA_MODEL` from the environment. The default model is
a development convenience, not a finalized product decision. The provider,
production model, timeout/retry policy, and model evaluation criteria remain
open for team review. No hosted provider or model is approved by this document.

## Presentation and human review

Generated summaries, needs, opportunities, and qualification values are
estimates. Show them as AI-generated and unverified until a person checks them
against reliable information. A human must review the content before using it
to make a sales, eligibility, or customer-impacting decision. Provider errors
must be surfaced explicitly; an error must never appear as a successful
analysis or be silently replaced with fabricated output.
