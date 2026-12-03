"""Calculate year-over-year inflation from two CPI index values."""

from decimal import Decimal, ROUND_HALF_UP


def calculate_cpi_yoy(
    current_index: Decimal,
    year_earlier_index: Decimal,
) -> Decimal:
    """
    Return the percentage change, rounded to one decimal place.

    The caller must supply the same CPI series for months
    exactly one year apart. This function only checks the
    numbers; the data adapter will check the series and dates.
    """

    for value in (current_index, year_earlier_index):
        # Type annotations document the contract but don't enforce it.
        # Require Decimal so floats cannot introduce binary rounding.
        if not isinstance(value, Decimal):
            raise TypeError("CPI index values must be Decimal objects.")

        # Reject missing/invalid numerical representations and
        # non-positive index values before doing any division.
        if not value.is_finite() or value <= 0:
            raise ValueError(
                "CPI index values must be finite and greater than zero."
            )

    # A ratio of 1.024 means prices are 1.024 times their old level.
    # Subtracting 1 and multiplying by 100 converts that to 2.4%.
    percentage_change = (
        (current_index / year_earlier_index) - Decimal("1")
    ) * Decimal("100")

    # Explicitly choose our rounding rule rather than relying on
    # Python's default rounding behavior.
    return percentage_change.quantize(
        Decimal("0.1"),
        rounding=ROUND_HALF_UP,
    )