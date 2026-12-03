from datetime import date

import pytest

from finance.period_validator import validate_reference_period
from finance.schemas import FinanceClaim


@pytest.mark.parametrize(
    "indicator, period, expected_status",
    [
        # Valid formats and calendar dates.
        ("cpi_inflation_yoy", "2025-09", "passed"),
        ("policy_rate", "2025-10-30", "passed"),

        # February 29 exists in a leap year.
        ("policy_rate", "2024-02-29", "passed"),

        # Missing information needs clarification.
        ("cpi_inflation_yoy", None, "needs_clarification"),

        # Incorrect format for the indicator.
        ("cpi_inflation_yoy", "2025-09-01", "failed"),
        ("policy_rate", "2025-10", "failed"),

        # Correct-looking formats, but impossible dates.
        ("cpi_inflation_yoy", "2025-13", "failed"),
        ("policy_rate", "2025-02-30", "failed"),

        # Future periods cannot be historical observations yet.
        ("cpi_inflation_yoy", "2027-01", "needs_clarification"),
        ("policy_rate", "2027-01-01", "needs_clarification"),
    ],
)
def test_reference_period(indicator, period, expected_status):
    # This test focuses only on date handling.
    # Evidence and number matching are separate checks.
    claim = FinanceClaim(
        source_id="source-1",
        supporting_quote="Example text for testing date validation.",
        claim_type="official_data",
        indicator=indicator,
        stated_value=2.4,
        reference_period=period,
    )

    result = validate_reference_period(
        claim,
        as_of=date(2026, 12, 3),
    )

    assert result["status"] == expected_status

    # Passed checks should have no error.
    # Other outcomes should explain why they did not pass.
    if expected_status == "passed":
        assert result["error"] is None
    else:
        assert result["error"]