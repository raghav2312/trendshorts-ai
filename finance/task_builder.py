"""
Build a structured task from text supplied by the user.

This module prepares input.
It does not call an LLM or check financial numbers.
"""

from datetime import date
from uuid import uuid4


def build_finance_task(
    text: str,
    source: str = "pasted by user",
    source_date: str | None = None,
) -> dict:
    """
    Convert pasted text into a task the extraction agent can read.

    source_date is the publication date, in YYYY-MM-DD format.
    It is not necessarily the period discussed in the text.
    """

    # Type annotations describe expected types, but Python
    # does not automatically enforce them for normal functions.
    if not isinstance(text, str):
        raise ValueError("The supplied text must be a string.")

    # Reject empty input, including strings containing only spaces.
    if not text.strip():
        raise ValueError("Please supply some text to check.")

    # Keep this first version's input size manageable.
    if len(text) > 20_000:
        raise ValueError("Please supply no more than 20,000 characters.")

    if not isinstance(source, str) or not source.strip():
        raise ValueError("Please supply a source name.")

    if source_date is not None:
        # Reject incorrect types before attempting date parsing.
        if not isinstance(source_date, str):
            raise ValueError("Source date must be a YYYY-MM-DD string.")

        try:
            # Parsing checks calendar validity.
            # For example, February 30 is not a real date.
            parsed_date = date.fromisoformat(source_date)
        except ValueError as exc:
            raise ValueError(
                "Source date must be a valid date in YYYY-MM-DD format."
            ) from exc

        # Require the exact format, even if Python accepts
        # another representation of the same date.
        if parsed_date.isoformat() != source_date:
            raise ValueError("Source date must use YYYY-MM-DD format.")

    return {
        # A unique identifier lets us distinguish separate runs,
        # even when the user submits identical text.
        "task_id": f"finance-{uuid4()}",

        "task_type": "finance_claim_check",

        # Keep this field compatible with our research harness.
        "topic": "Canadian economic claims",

        "input_data": {
            "sources": [
                {
                    # This identifies the evidence within this task.
                    # The agent must cite this ID in its extraction.
                    "id": "source-1",

                    "label": source.strip(),

                    # Preserve the original text so we can later
                    # check exact supporting quotes against it.
                    "text": text,

                    "published_at": source_date,
                }
            ]
        },
    }


# This block runs when you execute this module directly.
# It does not run when another file imports build_finance_task.
if __name__ == "__main__":
    import json

    # An illustrative claim, not a verified financial statement.
    sample_task = build_finance_task(
        text="Canada's annual inflation was 2.4% in September 2025.",
        source="Example supplied by user",
        source_date="2025-10-20",
    )

    # Pretty-print the dictionary so we can inspect its structure.
    print(json.dumps(sample_task, indent=2))