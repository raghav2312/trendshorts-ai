import pytest

from finance.comparison import compare_policy_rate
from finance.observation import OfficialObservation
from finance.schemas import FinanceClaim


def make_claim(value=2.25, period="2025-10-30"):
    """Create an illustrative claim for comparison tests."""

    return FinanceClaim(
        source_id="source-1",
        supporting_quote=(
            f"Canada's policy rate was {value}% on {period}."
        ),
        claim_type="official_data",
        indicator="policy_rate",
        stated_value=value,
        reference_period=period,
    )


@pytest.fixture
def observation():
    # Synthetic fixture: no network call is made by these tests.
    return OfficialObservation(
        indicator="policy_rate",
        value="2.25",
        unit="percent",
        reference_period="2025-10-30",
        source_name="Synthetic test source",
        source_url="https://example.org/observation",
        series_id="test-series",
        retrieved_at="2026-12-03T19:00:00Z",
        method="Synthetic test fixture.",
    )


@pytest.mark.parametrize(
    "value, expected_status",
    [
        (2.25, "matches"),
        (2.50, "conflicts"),
        (2.2501, "conflicts"),  # No hidden tolerance.
    ],
)
def test_compares_values(observation, value, expected_status):
    result = compare_policy_rate(make_claim(value=value), observation)

    assert result["status"] == expected_status


def test_same_value_on_wrong_date_is_not_a_match(observation):
    claim = make_claim(period="2025-10-29")

    result = compare_policy_rate(claim, observation)

    assert result["status"] == "insufficient_evidence"


def test_missing_observation_is_not_a_conflict():
    result = compare_policy_rate(make_claim(), None)

    assert result["status"] == "insufficient_evidence"


def test_missing_claim_value_needs_clarification(observation):
    claim = make_claim()
    claim.stated_value = None

    result = compare_policy_rate(claim, observation)

    assert result["status"] == "needs_clarification"


def test_forecast_is_not_verified_as_history(observation):
    claim = make_claim()
    claim.claim_type = "forecast"

    result = compare_policy_rate(claim, observation)

    assert result["status"] == "needs_clarification"


def test_different_indicator_is_not_a_match(observation):
    # Construct another valid observation with different semantics.
    data = observation.model_dump()
    data["indicator"] = "cpi_inflation_yoy"
    data["reference_period"] = "2025-10"

    cpi_observation = OfficialObservation.model_validate(data)

    result = compare_policy_rate(make_claim(), cpi_observation)

    assert result["status"] == "insufficient_evidence"