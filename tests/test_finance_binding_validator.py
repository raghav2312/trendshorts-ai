import pytest

from finance.binding_validator import validate_claim_binding
from finance.schemas import FinanceClaim


@pytest.mark.parametrize(
    "quote, indicator, value, period, expected_status",
    [
        (
            "Canada's annual inflation was 2.4% in September 2025.",
            "cpi_inflation_yoy", 2.4, "2025-09", "passed",
        ),
        (
            "The Bank of Canada's policy rate was 2.25% on 2025-10-30.",
            "policy_rate", 2.25, "2025-10-30", "passed",
        ),

        # Right number, wrong extracted month.
        (
            "Canada's annual inflation was 2.4% in September 2025.",
            "cpi_inflation_yoy", 2.4, "2025-08", "failed",
        ),

        # The sentence is about inflation, not the policy rate.
        (
            "Canada's annual inflation was 2.4% in September 2025.",
            "policy_rate", 2.4, "2025-09-01", "failed",
        ),

        # Negation changes the meaning.
        (
            "Canada's annual inflation was not 2.4% in September 2025.",
            "cpi_inflation_yoy", 2.4, "2025-09",
            "needs_clarification",
        ),

        # A conditional is not an assertion that this happened.
        (
            "If Canada's annual inflation was 2.4% in September 2025.",
            "cpi_inflation_yoy", 2.4, "2025-09",
            "needs_clarification",
        ),

        # Missing year must not be silently supplied by the model.
        (
            "Canada's annual inflation was 2.4% in September.",
            "cpi_inflation_yoy", 2.4, "2025-09",
            "needs_clarification",
        ),
    ],
)
def test_claim_binding(
    quote, indicator, value, period, expected_status
):
    claim = FinanceClaim(
        source_id="source-1",
        supporting_quote=quote,
        claim_type="official_data",
        indicator=indicator,
        stated_value=value,
        reference_period=period,
    )

    result = validate_claim_binding(
        claim,
        source_text=quote,
    )

    assert result["status"] == expected_status


def test_rejects_quote_clipped_from_conditional():
    # The quoted fragment looks factual by itself.
    quote = "Canada's annual inflation was 2.4% in September 2025."

    # But the complete source sentence is conditional.
    source_text = "Imagine if " + quote

    claim = FinanceClaim(
        source_id="source-1",
        supporting_quote=quote,
        claim_type="official_data",
        indicator="cpi_inflation_yoy",
        stated_value=2.4,
        reference_period="2025-09",
    )

    result = validate_claim_binding(claim, source_text)

    assert result["status"] == "needs_clarification"