from datetime import date

import pytest

from finance.mock_provider import MockFinanceProvider, SAMPLE_TEXT
from finance.task_builder import build_finance_task
from finance.validator import validate_finance_output


AS_OF = date(2026, 12, 3)


@pytest.fixture
def sample():
    task = build_finance_task(text=SAMPLE_TEXT)
    response = MockFinanceProvider().generate(task)

    return task, response.content


def test_valid_extraction_passes(sample):
    task, content = sample

    result = validate_finance_output(task, content, as_of=AS_OF)

    assert result == {"status": "passed", "error": None}


def test_invalid_schema_fails(sample):
    task, content = sample

    # The schema forbids extra fields.
    content["verified"] = True

    result = validate_finance_output(task, content, as_of=AS_OF)

    assert result["status"] == "failed"
    assert "Invalid extraction structure" in result["error"]


def test_invented_evidence_fails(sample):
    task, content = sample

    content["claims"][0]["source_id"] = "invented-source"

    result = validate_finance_output(task, content, as_of=AS_OF)

    assert result["status"] == "failed"
    assert "Unknown source ID" in result["error"]


def test_missing_period_in_source_needs_clarification(sample):
    task, content = sample

    # Remove the period from BOTH the evidence and the extraction.
    text = "Canada's annual inflation was 2.4%."

    task["input_data"]["sources"][0]["text"] = text

    claim = content["claims"][0]
    claim["supporting_quote"] = text
    claim["reference_period"] = None

    result = validate_finance_output(task, content, as_of=AS_OF)

    assert result["status"] == "needs_clarification"


def test_wrong_extracted_value_fails(sample):
    task, content = sample

    content["claims"][0]["stated_value"] = 9.9

    result = validate_finance_output(task, content, as_of=AS_OF)

    assert result["status"] == "failed"
    assert "[value]" in result["error"]


def test_failure_takes_priority_over_clarification(sample):
    task, content = sample

    claim = content["claims"][0]

    # Missing value requires clarification.
    claim["stated_value"] = None

    # An impossible month is an extraction error.
    claim["reference_period"] = "2025-13"

    result = validate_finance_output(task, content, as_of=AS_OF)

    assert result["status"] == "failed"
    assert "[period]" in result["error"]