import pytest

from finance.schemas import FinanceClaim
from finance.value_validator import validate_stated_value


@pytest.mark.parametrize(
    "quote, value, expected_status",
    [
        # Equivalent ways of writing the same percentage.
        ("Inflation was 2.4%.", 2.4, "passed"),
        ("Inflation was 2.40 percent.", 2.4, "passed"),
        ("Inflation was 2.4 per cent.", 2.4, "passed"),

        # Negative inflation is also a possible numeric input.
        ("Inflation was -0.5%.", -0.5, "passed"),

        # The agent extracted a different number.
        ("Inflation was 2.4%.", 2.1, "failed"),

        # Multiple percentages must not silently pass.
        (
            "Inflation was 2.4% in September versus 2.1% in August.",
            2.1,
            "needs_clarification",
        ),

        # A bare number does not explicitly establish percentage units.
        ("Inflation was 2.4.", 2.4, "needs_clarification"),

        # Missing extracted value.
        ("Inflation was 2.4%.", None, "needs_clarification"),
    ],
)
def test_stated_value(quote, value, expected_status):
    claim = FinanceClaim(
        source_id="source-1",
        supporting_quote=quote,
        claim_type="official_data",
        indicator="cpi_inflation_yoy",
        stated_value=value,
        reference_period="2025-09",
    )

    result = validate_stated_value(claim)

    assert result["status"] == expected_status

    if expected_status == "passed":
        assert result["error"] is None
    else:
        assert result["error"]