from datetime import date
from decimal import Decimal
from urllib.parse import parse_qs, urlparse

import pytest

from finance.bank_of_canada import (
    OfficialDataError,
    get_policy_rate,
)


def test_converts_api_response_into_observation():
    requested_urls = []

    def fake_fetch(url):
        requested_urls.append(url)

        # A small fixture matching the API's observation format.
        return {
            "observations": [
                {
                    "d": "2025-10-30",
                    "V39079": {"v": "2.25"},
                }
            ]
        }

    observation = get_policy_rate(
        date(2025, 10, 30),
        fetcher=fake_fetch,
    )

    assert observation is not None
    assert observation.value == Decimal("2.25")
    assert observation.reference_period == "2025-10-30"
    assert observation.series_id == "V39079"
    assert observation.retrieved_at.utcoffset() is not None
    assert str(observation.source_url) == requested_urls[0]

    # Confirm that the request targets the intended date.
    query = parse_qs(urlparse(requested_urls[0]).query)

    assert query["start_date"] == ["2025-10-30"]
    assert query["end_date"] == ["2025-10-30"]


def test_no_observation_returns_none():
    result = get_policy_rate(
        date(2025, 11, 1),
        fetcher=lambda url: {"observations": []},
    )

    assert result is None


def test_does_not_substitute_another_date():
    def fake_fetch(url):
        return {
            "observations": [
                {
                    "d": "2025-10-31",
                    "V39079": {"v": "2.25"},
                }
            ]
        }

    result = get_policy_rate(
        date(2025, 11, 1),
        fetcher=fake_fetch,
    )

    assert result is None


def test_malformed_response_raises_error():
    with pytest.raises(OfficialDataError):
        get_policy_rate(
            date(2025, 10, 30),
            fetcher=lambda url: {"unexpected": "response"},
        )


def test_invalid_numeric_value_raises_error():
    def fake_fetch(url):
        return {
            "observations": [
                {
                    "d": "2025-10-30",
                    "V39079": {"v": "not-a-number"},
                }
            ]
        }

    with pytest.raises(OfficialDataError):
        get_policy_rate(date(2025, 10, 30), fetcher=fake_fetch)


def test_source_failure_remains_an_error():
    def fake_fetch(url):
        raise OfficialDataError("Simulated source outage.")

    with pytest.raises(OfficialDataError, match="Simulated source outage"):
        get_policy_rate(date(2025, 10, 30), fetcher=fake_fetch)