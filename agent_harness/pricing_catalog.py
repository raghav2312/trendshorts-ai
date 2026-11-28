
from agent_harness.pricing import calculate_api_cost


# All prices are in USD per 1 million tokens.
#
# This catalogue initially supports one model.
# Rates should be verified against official provider
# documentation before actual cost reporting.
#
# Claude Sonnet 4.6: standard API rates with 5-minute
# prompt caching.
MODEL_PRICING = {
    "claude-sonnet-4-6": {
        "input_price": 3.00,
        "output_price": 15.00,
        "cached_read_price": 0.30,
        "cached_write_price": 3.75,
    },
}


def estimate_model_cost(
    model,
    input_tokens,
    output_tokens,
    cached_read_tokens=0,
    cached_write_tokens=0,
):
    """
    Calculate an API-equivalent cost for a known model.

    This is an estimate, not a verified API charge.
    Subscription usage must not be treated as billed cost.
    """

    # Avoid silently assigning incorrect prices to a model
    # that does not exist in our catalogue.
    if model not in MODEL_PRICING:
        raise ValueError(
            f"No pricing configured for model: {model}"
        )

    # Retrieve the model's individual token pricing rates.
    prices = MODEL_PRICING[model]

    # Delegate the arithmetic to our reusable calculator
    # instead of duplicating the cost formula here.
    return calculate_api_cost(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_read_tokens=cached_read_tokens,
        cached_write_tokens=cached_write_tokens,
        **prices,
    )
