"""Tests for preparing finance claim-checking tasks."""

import pytest

from finance.task_builder import build_finance_task


def test_preserves_source_text():
    # Preserve whitespace too: later we will match exact quotes
    # against the original evidence.
    original_text = "  Canada's annual inflation was 2.4%.  "

    task = build_finance_task(
        text=original_text,
        source="Example article",
        source_date="2025-10-20",
    )

    # sources is a list; [0] selects its first source.
    evidence = task["input_data"]["sources"][0]

    assert evidence["text"] == original_text
    assert evidence["label"] == "Example article"
    assert evidence["published_at"] == "2025-10-20"
    assert evidence["id"] == "source-1"


def test_publication_date_can_be_unknown():
    # Missing information should remain missing.
    # The builder must not substitute today's date.
    task = build_finance_task(text="An example claim.")

    evidence = task["input_data"]["sources"][0]

    assert evidence["published_at"] is None


def test_each_task_gets_a_different_id():
    # Identical inputs can represent separate user requests.
    first = build_finance_task(text="An example claim.")
    second = build_finance_task(text="An example claim.")

    assert first["task_id"] != second["task_id"]


@pytest.mark.parametrize("invalid_text", ["", "   ", None, 123])
def test_rejects_invalid_text(invalid_text):
    # This test passes only if the function raises ValueError.
    with pytest.raises(ValueError):
        build_finance_task(text=invalid_text)


def test_rejects_oversized_text():
    # Multiplying a string repeats it.
    # This produces 20,001 characters—above our limit.
    with pytest.raises(ValueError):
        build_finance_task(text="a" * 20_001)


@pytest.mark.parametrize(
    "invalid_date",
    [
        "2025-02-30",  # Correct format, impossible calendar date.
        "20-10-2025",  # Wrong format.
        "20251020",    # Compact format; our contract requires hyphens.
        "",            # Empty string is not an unknown date; use None.
    ],
)
def test_rejects_invalid_publication_date(invalid_date):
    with pytest.raises(ValueError):
        build_finance_task(
            text="An example claim.",
            source_date=invalid_date,
        )


@pytest.mark.parametrize("invalid_source", ["", "   ", None])
def test_rejects_invalid_source_name(invalid_source):
    with pytest.raises(ValueError):
        build_finance_task(
            text="An example claim.",
            source=invalid_source,
        )