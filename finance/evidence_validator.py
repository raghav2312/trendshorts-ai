"""Check extracted claims against the evidence supplied in the task."""

from finance.schemas import FinanceExtraction


class FinanceEvidenceError(ValueError):
    """An extraction references missing or invented evidence."""


def validate_finance_evidence(
    extraction: FinanceExtraction,
    task: dict,
) -> None:
    """
    Raise FinanceEvidenceError if an evidence check fails.

    Return None if all checks pass.
    Passing means the references and quotes exist—not that claims are true.
    """

    # Prevent empty responses and unexpectedly large extractions.
    if not 1 <= len(extraction.claims) <= 8:
        raise FinanceEvidenceError(
            "The extraction must contain between 1 and 8 claims."
        )

    # Convert the list of sources into a dictionary keyed by ID.
    #
    # Before:
    # [{"id": "source-1", "text": "...", ...}]
    #
    # After:
    # {"source-1": {"id": "source-1", "text": "...", ...}}
    #
    # This lets us look up a source directly using its ID.
    sources_by_id = {
        source["id"]: source
        for source in task["input_data"]["sources"]
    }

    for claim in extraction.claims:
        # Check the ID before trying to look it up.
        # Otherwise an unknown ID would cause a generic KeyError.
        if claim.source_id not in sources_by_id:
            raise FinanceEvidenceError(
                f"Unknown source ID: {claim.source_id}"
            )

        # Retrieve the specific source cited by this claim.
        source = sources_by_id[claim.source_id]

        quote = claim.supporting_quote

        # min_length=1 in our schema still permits a single space.
        # Reject quotes that contain only whitespace.
        if not quote.strip():
            raise FinanceEvidenceError(
                "The supporting quote cannot be blank."
            )

        # For strings, `in` checks whether one string occurs
        # inside another. Matching is exact and case-sensitive.
        if quote not in source["text"]:
            raise FinanceEvidenceError(
                f"Supporting quote was not found in source "
                f"{claim.source_id}."
            )