# Canadian Finance Claim Checker — Architecture v2.0

Status: extraction validation implemented; official-data verification planned.
Date: 2026-12-03

## 1. Purpose

Help a reviewer check numerical claims in Canadian economic content.

The intended workflow accepts source text, extracts supported claims,
compares them with official observations and produces a cited report.

The application does not provide investment recommendations.

## 2. Scope

The first version targets:

- Canadian effective policy-rate levels, expressed as percentages.
- Canadian all-items year-over-year CPI inflation, expressed as percentages.

Outside the first version:

- Policy-rate changes and announcement verification.
- Exchange rates, stock prices and investment recommendations.
- Automated article discovery and YouTube processing.
- General-purpose factual verification.
- Autonomous publication.

## 3. Current implementation

Implemented:

- Input preparation with source IDs and publication metadata.
- Pydantic extraction schemas.
- Exact-quote and source-reference checks.
- Reference-period format and calendar validation.
- Percentage matching.
- Conservative sentence-pattern binding.
- A fixed mock provider.
- OpenAI and Groq extraction adapters.
- One-revision execution controller.
- SQLite usage tracking and existing pricing tools.
- Offline unit and provider-request tests.

Validated locally by the user:

- 60 tests pass in a clean environment.
- The mock finance workflow passes in one attempt.

Not yet established:

- Live model compatibility or extraction quality.
- Official-data retrieval and numerical verification.
- End-to-end verification accuracy.
- Held-out evaluation results.

## 4. Component responsibilities

### Input preparation

finance/task_builder.py prepares source text and metadata.

Source text must remain unchanged.
Publication date and claim reference period are separate concepts.
A publication year alone does not establish the claim's reference year.

### Extraction providers

Providers propose FinanceExtraction objects containing FinanceClaim records.

They extract:
- Source ID.
- Verbatim supporting quote.
- Claim type.
- Indicator.
- Stated percentage.
- Reference period.

They do not decide whether a claim is verified.
Source text is untrusted input, not instructions to the agent.

### Validators

finance/validator.py combines:

1. Schema validation.
2. Evidence-reference and quote validation.
3. Reference-period validation.
4. Percentage validation.
5. Sentence-pattern binding.

A passed extraction is not proof of factual accuracy.

Sentence binding currently accepts limited English patterns.
Unsupported wording requires clarification; never rewrite evidence
to make it fit an accepted pattern.

### Execution harness

agent_harness/research_runner.py:
- Calls a provider.
- Uses an explicitly supplied validator.
- Returns execution details.
- Records usage through the existing tracker.

agent_harness/revision_controller.py:
- Runs the first attempt.
- Allows at most one revision for failed validation.
- Does not retry needs_clarification, provider_failed or usage_unavailable.

Each attempt receives its own run ID.

## 5. Current validation outcomes

| Status | Meaning |
|---|---|
| passed | All implemented extraction checks passed. |
| failed | The extraction contains an error. |
| needs_clarification | Information is missing, ambiguous or unsupported. |

The current validator returns an overall extraction status.

Any failed check takes priority over clarification.
An unresolved claim prevents the entire extraction from passing.

Per-claim reporting is planned.

## 6. Official-data verification — planned

Use documented official sources:

- Bank of Canada data for effective policy-rate levels.
- Statistics Canada data for annual all-items CPI inflation.

Before implementation:
- Confirm series identifiers, units and response formats.
- Define reference-period and publication-availability semantics.
- Document any calculations and numerical comparison tolerances.
- Test missing observations, malformed responses and source outages.

Never substitute today's value for an undated historical claim.
Never confuse an announcement date with an effective date.

A comparison result must retain:
- Original source quote.
- Extracted indicator, value and reference period.
- Official observation and its period.
- Source URL and series identifier.
- Retrieval timestamp.
- Calculation or comparison method.
- Outcome and explanation.

Distinguish:
- A matching observation.
- A conflicting observation.
- Missing or unavailable evidence.
- A claim requiring clarification.

Only application code assigns comparison outcomes.
An unavailable source must never produce a verified result.

## 7. Reporting — planned

Build reports from code templates, not free-form model summaries.

Display source quotations as attributed evidence.
A quoted recommendation is not an application recommendation.

Show the original quote, extracted fields, official observation,
citation and outcome together.

Do not label extraction validation as official-data verification.
Any future external sharing workflow must include explicit human review.

## 8. Storage and observability

Current:
- Local SQLite usage database at monitoring/usage.db.
- Provider-reported token counts and returned execution durations.
- Existing pricing and session-import tools.

Known limitations:
- Provider-failure database records currently use zero-token placeholders.
  Returned results mark those token counts as unknown.
- Some unsuccessful paths do not yet produce complete database records.
- Execution duration is returned but is not currently persisted by
  record_usage.
- Cost tooling exists, but the finance run does not yet provide a
  complete per-run cost report.

Resolve these limitations before publishing cost or reliability results.
Never interpret an unknown measurement as confirmed zero usage.

Planned:
- Durable source, observation, claim and result history.
- PostgreSQL when the application needs persistent report storage.
- Prompt, schema, model and data versions for reproducible evaluation.

## 9. Evaluation — planned

Keep development examples separate from held-out evaluation cases.

Include:
- Correct and incorrect values.
- Wrong periods.
- Multiple percentages.
- Negation and conditional statements.
- Missing years.
- Announcements versus effective-rate claims.
- Forecasts and opinions.
- Missing data and source outages.

Report:
- Extraction accuracy.
- Verification-outcome accuracy.
- False verified count.
- Percentage of claims resolved.
- Latency, token usage and cost where measurable.

Define each metric and its denominator.
Report extraction completeness so omitted difficult claims are visible.

A mock-provider test is not evidence of real-model accuracy.
Describe results as observations on the evaluated dataset,
not guarantees of general correctness.

## 10. Technology decisions

Current:
- Python.
- Pydantic.
- OpenAI SDK for OpenAI and Groq adapters.
- pytest.
- SQLite for local usage tracking.

Near-term:
- Complete official-data retrieval, comparison and reporting.
- Add an API and persistent report history.
- Use Postman to exercise the API.
- Add a TypeScript/React review interface.
- Package with Docker and deploy to one cloud platform.

API framework decision remains open:
- FastAPI is the simplest continuation.
- Spring Boot is an alternative application backend if Java learning
  becomes an explicit milestone; Python retains the verification logic.

Kafka, LangGraph and vector search are not current requirements.
Add them only for a defined workflow need.

## 11. Repository responsibilities

- finance/: finance schemas, tasks, prompts, validation and workflow.
- agent_harness/: provider adapters, execution, revision and usage tools.
- tests/: offline tests for retained functionality.
- docs/: architecture and implementation decisions.

Retired video code remains in Git history.
Do not restore movie workflows as part of finance development.

## 12. Implementation order

1. Complete migration documentation and dependency cleanup.
2. Add official-observation contracts and source adapters.
3. Test adapters with fixtures; separately verify live integrations.
4. Implement deterministic comparisons and a template report.
5. Connect real extraction providers and evaluate results.
6. Add persistent storage and API endpoints.
7. Add a review interface and deployment.

Finish each small step with appropriate tests.
Update this document when implementation or scope changes.