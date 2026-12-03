from datetime import date
from unittest.mock import Mock

import pytest

from agent_harness import usage_tracker
from agent_harness.providers import LLMResponse
from finance.bank_of_canada import OfficialDataError
from finance.observation import OfficialObservation
from finance.task_builder import build_finance_task
from finance.workflow import run_finance_check


@pytest.fixture(autouse=True)
def isolate_usage_database(monkeypatch, tmp_path):
    # Every test gets a temporary database.
    # Tests must not write to your real monitoring/usage.db.
    monkeypatch.setattr(
        usage_tracker,
        "DB_PATH",
        tmp_path / "usage.db",
    )


def make_task_and_provider(value=2.25):
    text = (
        f"Canada's policy rate was {value}% on 2025-10-30."
    )

    task = build_finance_task(text=text)

    content = {
        "claims": [{
            "source_id": "source-1",
            "supporting_quote": text,
            "claim_type": "official_data",
            "indicator": "policy_rate",
            "stated_value": value,
            "reference_period": "2025-10-30",
        }]
    }

    provider = Mock()

    provider.generate.return_value = LLMResponse(
        provider="mock",
        model="workflow-test",
        content=content,
        input_tokens=0,
        output_tokens=0,
        cached_input_tokens=0,
    )

    return task, provider


@pytest.fixture
def observation():
    return OfficialObservation(
        indicator="policy_rate",
        value="2.25",
        unit="percent",
        reference_period="2025-10-30",
        source_name="Synthetic test source",
        source_url="https://example.org/observation",
        series_id="test-series",
        retrieved_at="2026-12-03T19:00:00Z",
        method="Synthetic fixture.",
    )


@pytest.mark.parametrize(
    "claimed_value, expected",
    [(2.25, "matches"), (2.50, "conflicts")],
)
def test_valid_claim_reaches_comparison(
    observation, claimed_value, expected
):
    task, provider = make_task_and_provider(claimed_value)
    lookup = Mock(return_value=observation)

    report = run_finance_check(
        task,
        provider,
        as_of=date(2026, 12, 3),
        rate_lookup=lookup,
    )

    lookup.assert_called_once_with(date(2025, 10, 30))

    assert report["extraction_run"]["status"] == "passed"
    assert report["comparisons"][0]["comparison"]["status"] == expected

    # Confirm the report retains the evidence URL.
    assert report["comparisons"][0]["observation"]["source_url"] == (
        str(observation.source_url)
    )


def test_invalid_extraction_never_calls_official_source():
    task, provider = make_task_and_provider()

    # The source says 2.25%, but the provider extracts 9.99%.
    provider.generate.return_value.content["claims"][0][
        "stated_value"
    ] = 9.99

    lookup = Mock()

    report = run_finance_check(
        task,
        provider,
        as_of=date(2026, 12, 3),
        rate_lookup=lookup,
    )

    assert report["extraction_run"]["status"] == "failed"
    assert report["comparisons"] == []
    lookup.assert_not_called()

    # The fake provider repeats its bad extraction on revision.
    # The controller stops after two attempts.
    assert provider.generate.call_count == 2


def test_source_outage_does_not_refute_claim():
    task, provider = make_task_and_provider()

    lookup = Mock(
        side_effect=OfficialDataError("Simulated outage.")
    )

    report = run_finance_check(
        task,
        provider,
        as_of=date(2026, 12, 3),
        rate_lookup=lookup,
    )

    result = report["comparisons"][0]

    assert result["comparison"]["status"] == "insufficient_evidence"
    assert result["observation"] is None