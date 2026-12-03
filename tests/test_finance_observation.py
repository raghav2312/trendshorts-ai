from decimal import Decimal

import pytest
from pydantic import ValidationError

from finance.observation import OfficialObservation


@pytest.fixture
def observation_data():
    # Synthetic data for testing the model.
    # This is not a downloaded official observation.
    return {
        "indicator": "policy_rate",
        "value": "2.25",
        "unit": "percent",
        "reference_period": "2025-10-30",
        "source_name": "Synthetic test source",
        "source_url": "https://example.org/test-observation",
        "series_id": "test-series",
        "retrieved_at": "2026-12-03T15:00:00+00:00",
        "method": "Synthetic fixture; no external retrieval.",
    }


def test_accepts_valid_observation(observation_data):
    observation = OfficialObservation(**observation_data)

    assert observation.value == Decimal("2.25")
    assert observation.retrieved_at.utcoffset() is not None


def test_accepts_monthly_cpi_period(observation_data):
    observation_data["indicator"] = "cpi_inflation_yoy"
    observation_data["reference_period"] = "2025-09"

    observation = OfficialObservation(**observation_data)

    assert observation.reference_period == "2025-09"


@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("reference_period", "2025-02-30"),
        ("reference_period", "2025-10"),
        ("retrieved_at", "2026-12-03T15:00:00"),
        ("source_url", "not-a-url"),
        ("value", "NaN"),
        ("value", "Infinity"),
        ("unit", "dollars"),
    ],
)
def test_rejects_invalid_observation(
    observation_data, field, invalid_value
):
    observation_data[field] = invalid_value

    with pytest.raises(ValidationError):
        OfficialObservation(**observation_data)


def test_observation_cannot_be_reassigned(observation_data):
    observation = OfficialObservation(**observation_data)

    with pytest.raises(ValidationError):
        observation.value = Decimal("9.99")