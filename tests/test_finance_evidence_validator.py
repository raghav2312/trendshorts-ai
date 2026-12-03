import pytest

from finance.evidence_validator import (
    FinanceEvidenceError,
    validate_finance_evidence,
)
from finance.mock_provider import MockFinanceProvider, SAMPLE_TEXT
from finance.schemas import FinanceExtraction
from finance.task_builder import build_finance_task


@pytest.fixture
def sample():
    """Prepare a fresh task and extraction for each test."""

    task = build_finance_task(text=SAMPLE_TEXT)

    response = MockFinanceProvider().generate(task)

    # response.content is a dictionary.
    # Convert it into a validated FinanceExtraction object.
    extraction = FinanceExtraction.model_validate(response.content)

    return task, extraction


def test_accepts_existing_source_and_quote(sample):
    task, extraction = sample

    # Success means the function finishes without raising an error.
    validate_finance_evidence(extraction, task)


def test_rejects_invented_source_id(sample):
    task, extraction = sample

    extraction.claims[0].source_id = "source-999"

    with pytest.raises(FinanceEvidenceError, match="Unknown source ID"):
        validate_finance_evidence(extraction, task)


def test_rejects_invented_quote(sample):
    task, extraction = sample

    extraction.claims[0].supporting_quote = "Inflation was 9.9%."

    with pytest.raises(FinanceEvidenceError, match="quote was not found"):
        validate_finance_evidence(extraction, task)


def test_rejects_blank_quote(sample):
    task, extraction = sample

    extraction.claims[0].supporting_quote = "   "

    with pytest.raises(FinanceEvidenceError, match="cannot be blank"):
        validate_finance_evidence(extraction, task)


@pytest.mark.parametrize("claim_count", [0, 9])
def test_rejects_invalid_claim_count(sample, claim_count):
    task, extraction = sample

    # Build either an empty list or nine independent claim copies.
    original_claim = extraction.claims[0]

    extraction.claims = [
        original_claim.model_copy(deep=True)
        for _ in range(claim_count)
    ]

    with pytest.raises(FinanceEvidenceError, match="between 1 and 8"):
        validate_finance_evidence(extraction, task)