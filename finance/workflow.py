"""Coordinate extraction, validation and policy-rate comparison."""

from collections.abc import Callable
from datetime import date
from functools import partial

from agent_harness.revision_controller import execute_with_one_revision
from finance.bank_of_canada import OfficialDataError, get_policy_rate
from finance.comparison import compare_policy_rate
from finance.observation import OfficialObservation
from finance.schemas import FinanceExtraction
from finance.validator import validate_finance_output


def run_finance_check(
    task: dict,
    provider,
    *,
    as_of: date,
    rate_lookup: Callable[
        [date], OfficialObservation | None
    ] = get_policy_rate,
) -> dict:
    """
    Validate an extraction before requesting official observations.

    rate_lookup is injectable so tests do not need network access.
    """

    finance_validator = partial(
        validate_finance_output,
        as_of=as_of,
    )

    extraction_run = execute_with_one_revision(
        task,
        provider,
        validator=finance_validator,
        agent_role="finance_claim_check",
    )

    # Keep execution details separate from comparison outcomes.
    report = {
        "task_id": task["task_id"],
        "extraction_run": extraction_run,
        "comparisons": [],
    }

    # Critical gate: never fetch or compare official data
    # when the extraction has not passed validation.
    if extraction_run["status"] != "passed":
        return report

    extraction = FinanceExtraction.model_validate(
        extraction_run["final_result"]["content"]
    )

    for claim in extraction.claims:
        observation = None

        if claim.indicator != "policy_rate":
            # CPI extraction exists, but its official-data adapter
            # has not been implemented yet.
            comparison = {
                "status": "insufficient_evidence",
                "explanation": (
                    "Official-data lookup for this indicator "
                    "is not implemented yet."
                ),
            }

        else:
            # Calendar validity was already checked by the validator.
            reference_date = date.fromisoformat(
                claim.reference_period
            )

            try:
                observation = rate_lookup(reference_date)

            except OfficialDataError:
                # An unavailable source does not make a claim false.
                comparison = {
                    "status": "insufficient_evidence",
                    "explanation": (
                        "The official source could not provide usable data."
                    ),
                }

            else:
                # This block runs only if the lookup did not raise.
                comparison = compare_policy_rate(
                    claim,
                    observation,
                )

        report["comparisons"].append({
            # Preserve the quote and extracted fields.
            "claim": claim.model_dump(mode="json"),

            # Preserve the official value and citation, if available.
            "observation": (
                observation.model_dump(mode="json")
                if observation is not None
                else None
            ),

            "comparison": comparison,
        })

    return report