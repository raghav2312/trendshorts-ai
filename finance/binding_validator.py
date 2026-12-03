"""
Check that a complete source sentence supports the extracted fields.

This first version accepts a limited set of English sentence patterns.
It does not attempt to understand arbitrary financial prose.
"""

import calendar
import re
from decimal import Decimal

from finance.schemas import FinanceClaim


# Build a lookup such as:
# {"january": 1, "february": 2, ..., "december": 12}
#
# calendar.month_name starts with an empty string at index 0.
# `if name` skips that empty entry.
MONTH_NUMBERS = {
    name.lower(): number
    for number, name in enumerate(calendar.month_name)
    if name
}

# Produce: "january|february|march|..."
# In a regex, | means "or".
MONTH_OPTIONS = "|".join(MONTH_NUMBERS)

# Named group: we can retrieve this number with match.group("value").
PERCENTAGE = (
    r"(?P<value>-?[0-9]+(?:\.[0-9]+)?)"
    r"\s*(?:%|percent|per\s+cent)"
)

CPI_PATTERN = re.compile(
    r"(?:Canada's|Canadian) "
    r"(?:annual|year-over-year) "
    r"(?:CPI inflation|inflation) was "
    + PERCENTAGE
    + r" in (?P<month>"
    + MONTH_OPTIONS
    + r") (?P<year>[0-9]{4})[.]?",
    re.IGNORECASE,
)

RATE_PATTERN = re.compile(
    r"(?:The )?(?:Bank of Canada's|Canada's|Canadian) "
    r"(?:effective )?policy rate was "
    + PERCENTAGE
    + r" on (?P<period>[0-9]{4}-[0-9]{2}-[0-9]{2})[.]?",
    re.IGNORECASE,
)


def validate_claim_binding(
    claim: FinanceClaim,
    source_text: str,
) -> dict:
    """Check meaning within the limited supported sentence patterns."""

    if claim.claim_type != "official_data":
        return {
            "status": "needs_clarification",
            "error": "Only supported historical data claims can be bound.",
        }

    quote = claim.supporting_quote

    # Keep this function safe even when called independently.
    if not quote.strip() or quote not in source_text:
        return {
            "status": "failed",
            "error": "A nonblank exact source quote is required.",
        }

    # Split on sentence-ending punctuation followed by whitespace,
    # or on newlines. This avoids splitting the decimal in "2.4".
    #
    # This is a simple sentence splitter, not a complete language parser.
    source_sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+|\n+",
            source_text,
        )
        if sentence.strip()
    ]

    # Prevent selecting only a convenient fragment of a sentence.
    # A fragment could omit "not", "if", or another qualification.
    if quote not in source_sentences:
        return {
            "status": "needs_clarification",
            "error": "Supply a complete standalone source sentence.",
        }

    # fullmatch checks the entire quote, not just a matching fragment.
    cpi_match = CPI_PATTERN.fullmatch(quote)
    rate_match = RATE_PATTERN.fullmatch(quote)

    if cpi_match:
        expected_indicator = "cpi_inflation_yoy"

        month_name = cpi_match.group("month").lower()
        month_number = MONTH_NUMBERS[month_name]
        year = cpi_match.group("year")

        # :02d formats 9 as "09", so September becomes YYYY-09.
        expected_period = f"{year}-{month_number:02d}"
        expected_value = Decimal(cpi_match.group("value"))

    elif rate_match:
        expected_indicator = "policy_rate"
        expected_period = rate_match.group("period")
        expected_value = Decimal(rate_match.group("value"))

    else:
        return {
            "status": "needs_clarification",
            "error": (
                "The sentence is outside the supported patterns. "
                "Its meaning needs review."
            ),
        }

    if claim.stated_value is None:
        return {
            "status": "needs_clarification",
            "error": "The extracted percentage is missing.",
        }

    # Compare all three fields against the same source sentence.
    fields_match = (
        claim.indicator == expected_indicator
        and claim.reference_period == expected_period
        and Decimal(str(claim.stated_value)) == expected_value
    )

    if not fields_match:
        return {
            "status": "failed",
            "error": (
                "The extracted indicator, value or period "
                "does not match the source sentence."
            ),
        }

    return {
        "status": "passed",
        "error": None,
    }