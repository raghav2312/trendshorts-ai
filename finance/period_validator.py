"""Validate the reference period extracted for a financial claim."""

import re
from datetime import date

from finance.schemas import FinanceClaim


def validate_reference_period(
    claim: FinanceClaim,
    as_of: date,
) -> dict:
    """
    Check date format, calendar validity and whether it is in the future.

    as_of is the date we are performing the check.

    Passing does NOT prove that the date appears in the source.
    We will check that separately.
    """

    # Announcements, forecasts and opinions are outside our
    # historical numerical-verification workflow.
    if claim.claim_type != "official_data":
        return {
            "status": "needs_clarification",
            "error": "This claim is not a supported historical data claim.",
        }

    if claim.indicator is None:
        return {
            "status": "needs_clarification",
            "error": "A supported indicator is required.",
        }

    period = claim.reference_period

    # Missing information is not a malformed date.
    # Do not ask the model to invent a replacement.
    if period is None:
        return {
            "status": "needs_clarification",
            "error": "The claim needs an explicit reference period.",
        }

    # CPI is monthly; policy-rate levels refer to a particular day.
    is_monthly = claim.indicator == "cpi_inflation_yoy"

    expected_pattern = (
        r"[0-9]{4}-[0-9]{2}"
        if is_monthly
        else r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    )

    # fullmatch requires the ENTIRE string to match the pattern.
    # This checks formatting, but not whether the date is real.
    if re.fullmatch(expected_pattern, period) is None:
        return {
            "status": "failed",
            "error": "Reference period has an invalid format.",
        }

    try:
        # Python's date object requires a day.
        # For monthly CPI, use the first day only for date validation
        # and comparison. The actual reference period stays YYYY-MM.
        calendar_value = period + "-01" if is_monthly else period

        parsed_period = date.fromisoformat(calendar_value)

    except ValueError:
        # Examples: month 13, February 30, or year 0000.
        return {
            "status": "failed",
            "error": "Reference period is not a real calendar date.",
        }

    if parsed_period > as_of:
        return {
            "status": "needs_clarification",
            "error": (
                "The reference period is in the future; "
                "it cannot be checked as a historical observation."
            ),
        }

    return {
        "status": "passed",
        "error": None,
    }