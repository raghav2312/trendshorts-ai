"""Test CPI calculations without network calls or LLM usage."""

from decimal import Decimal

import pytest

from finance.cpi_math import calculate_cpi_yoy


@pytest.mark.parametrize(
    "current, previous, expected",
    [
        ("102.4", "100.0", "2.4"),   # Prices increased.
        ("98.0", "100.0", "-2.0"),   # Prices decreased.
        ("100.0", "100.0", "0.0"),   # Prices did not change.
        ("131.7", "129.5", "1.7"),   # Statistics Canada FAQ example.
    ],
)
def test_percentage_change(current, previous, expected):
    result = calculate_cpi_yoy(
        Decimal(current),
        Decimal(previous),
    )

    assert result == Decimal(expected)


@pytest.mark.parametrize(
    "invalid",
    ["0", "-1", "NaN", "Infinity"],
)
def test_rejects_invalid_indexes_in_either_position(invalid):
    value = Decimal(invalid)
    valid = Decimal("100")

    # Neither the current nor the year-earlier index may be invalid.
    with pytest.raises(ValueError):
        calculate_cpi_yoy(value, valid)

    with pytest.raises(ValueError):
        calculate_cpi_yoy(valid, value)


def test_rejects_float_input():
    with pytest.raises(TypeError):
        calculate_cpi_yoy(102.4, Decimal("100"))