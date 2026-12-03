"""Combine the finance validation stages into one entry point."""

from datetime import date

from pydantic import ValidationError

from finance.binding_validator import validate_claim_binding
from finance.evidence_validator import (
    FinanceEvidenceError,
    validate_finance_evidence,
)
from finance.period_validator import validate_reference_period
from finance.schemas import FinanceExtraction
from finance.value_validator import validate_stated_value


def validate_finance_output(
    task: dict,
    content: dict,
    *,
    as_of: date,
) -> dict:
    """
    Validate an extraction against its task.

    Results:
    - passed: all extraction checks passed
    - failed: the extraction contains an error
    - needs_clarification: the input cannot be checked confidently

    No official data is retrieved here.
    """

    try:
        # The provider returns a dictionary.
        # Convert it into our Pydantic model and check its structure.
        extraction = FinanceExtraction.model_validate(content)

    except ValidationError as exc:
        return {
            "status": "failed",
            "error": f"Invalid extraction structure: {exc}",
        }

    try:
        # Check claim count, source IDs and exact supporting quotes.
        validate_finance_evidence(extraction, task)

    except FinanceEvidenceError as exc:
        return {
            "status": "failed",
            "error": str(exc),
        }

    # These lookups are safe after the evidence checks pass.
    sources_by_id = {
        source["id"]: source
        for source in task["input_data"]["sources"]
    }

    failures = []
    clarifications = []

    # enumerate(..., start=1) gives us both:
    # claim_number: 1, 2, 3, ...
    # claim: the actual FinanceClaim object
    for claim_number, claim in enumerate(extraction.claims, start=1):
        source = sources_by_id[claim.source_id]

        # Run each independent check.
        # Collecting results lets us report multiple problems at once.
        checks = [
            (
                "period",
                validate_reference_period(claim, as_of=as_of),
            ),
            (
                "value",
                validate_stated_value(claim),
            ),
            (
                "binding",
                validate_claim_binding(
                    claim,
                    source_text=source["text"],
                ),
            ),
        ]

        for check_name, result in checks:
            if result["status"] == "passed":
                continue

            message = (
                f"Claim {claim_number} [{check_name}]: "
                f"{result['error']}"
            )

            if result["status"] == "failed":
                failures.append(message)
            else:
                clarifications.append(message)

    # A genuine extraction error takes priority.
    if failures:
        return {
            "status": "failed",
            "error": "\n".join(failures + clarifications),
        }

    if clarifications:
        return {
            "status": "needs_clarification",
            "error": "\n".join(clarifications),
        }

    return {
        "status": "passed",
        "error": None,
    } 