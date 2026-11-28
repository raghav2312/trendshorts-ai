
from decimal import Decimal


def calculate_api_cost(
    input_tokens,
    output_tokens,
    input_price,
    output_price,
    cached_read_tokens=0,
    cached_write_tokens=0,
    cached_read_price=0,
    cached_write_price=0,
):
    """
    Calculate the estimated API cost in USD.

    All prices are expressed in USD per 1 million tokens.

    Important:
    input_tokens must contain NON-CACHED input only.
    Cached tokens are priced separately to avoid double-counting.
    """

    # Validate the token counts before performing calculations.
    # Negative or fractional token counts are not meaningful.
    token_counts = (
        input_tokens,
        output_tokens,
        cached_read_tokens,
        cached_write_tokens,
    )

    if any(
        not isinstance(count, int)
        or isinstance(count, bool)
        or count < 0
        for count in token_counts
    ):
        raise ValueError(
            "Token counts must be non-negative integers."
        )

    # Convert prices to Decimal to avoid floating-point
    # precision problems when calculating monetary values.
    prices = [
        Decimal(str(price))
        for price in (
            input_price,
            output_price,
            cached_read_price,
            cached_write_price,
        )
    ]

    # An invalid price should never silently produce a cost.
    if any(not price.is_finite() or price < 0 for price in prices):
        raise ValueError(
            "Prices must be finite, non-negative numbers."
        )

    (
        input_rate,
        output_rate,
        cache_read_rate,
        cache_write_rate,
    ) = prices

    # Multiply each token category by its own pricing rate.
    # Different providers may charge less for cached reads
    # and sometimes more for creating cached content.
    total = (
        Decimal(input_tokens) * input_rate
        + Decimal(output_tokens) * output_rate
        + Decimal(cached_read_tokens) * cache_read_rate
        + Decimal(cached_write_tokens) * cache_write_rate
    )

    # Convert the pricing basis from per-million tokens
    # into the cost for the actual number of tokens used.
    return total / Decimal("1000000")
