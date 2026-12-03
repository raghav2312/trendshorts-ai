# Canadian Finance Claim Checker

A Python application being built to check Canadian economic claims
against official data, with traceable evidence and measured LLM usage.

## Current status

Implemented:
- Task creation from supplied text and source metadata.
- Structured extraction schemas.
- Evidence checks for source IDs and exact supporting quotes.
- Calendar-date and percentage validation.
- Conservative sentence-pattern checks that bind an indicator,
  percentage and reference period to its supporting quote.
- A mock extraction provider.
- OpenAI and Groq adapters with offline request-construction tests.
- A shared execution harness with usage tracking and at most one revision.

Not implemented yet:
- Retrieval of official financial observations.
- Comparison against official observations.
- A final verification report.
- A held-out evaluation of real model performance.
- A web API, database-backed report history and user interface.

Passing extraction validation does not mean a financial claim is true.
Live provider compatibility has not yet been established.

## Intended use case

Help a reviewer check numerical claims in Canadian economic content.

The first version targets:
- Bank of Canada effective policy-rate levels.
- Canadian all-items year-over-year CPI inflation.

The application is intended for evidence checking, not investment advice.

## Current workflow

1. Build a task containing the original text and source metadata.
2. Obtain structured claims from a provider.
3. Validate the response structure and evidence references.
4. Check dates, percentages and supported sentence patterns.
5. Request at most one revision for extraction errors.
6. Record execution details and reported token usage.

Official-data retrieval and comparison will follow these stages.

## Validation outcomes

| Status | Meaning |
|---|---|
| `passed` | The extraction passed the implemented checks. |
| `failed` | The extraction contains an error eligible for revision. |
| `needs_clarification` | Information is missing, ambiguous or outside supported patterns. |

Provider failures and unavailable usage measurements are tracked separately.

## Run the offline example

From the repository root, in your configured Python environment:

```powershell
py -m finance.run_validation
```

This uses a predetermined mock extraction, makes no external API calls
and writes a run record to `monitoring/usage.db`.

The example's financial statement is an illustrative input.
It has not been verified against official data by this application.

## Run tests

```powershell
py -m pytest -q
```

Provider tests use fake clients and require no API credentials.

## Project structure

- `finance/`: input preparation, schemas, prompts, validators and mock workflow.
- `agent_harness/`: provider adapters, execution, revision and usage/cost tooling.
- `tests/`: finance and shared-harness tests.
- `docs/`: project design documentation.
- `monitoring/usage.db`: local execution records.

## Current limitations

Sentence binding supports a limited set of English patterns.
Valid statements using other wording may need clarification.

Exact quotes preserve source wording but do not establish truth.
Publication dates do not establish a claim's reference year.

The application does not currently verify forecasts, opinions,
policy announcements, exchange rates or policy-rate changes.

## Project history

This project began as TrendShorts AI. Its reusable provider interfaces,
execution harness and usage tracking were retained during the transition
to financial claim checking. The retired video application remains
available in Git history.