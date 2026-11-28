
from agent_harness.pricing_catalog import estimate_model_cost
from agent_harness.usage_tracker import record_usage


def record_priced_usage(
    run_id,
    task_id,
    provider,
    model,
    agent_role,
    access_type,
    input_tokens,
    output_tokens,
    status,
    cached_read_tokens=0,
    cached_write_tokens=0,
    source_event_id=None,
):
    """
    Calculate estimated API-equivalent cost and save a usage event.

    The estimated cost is separate from actual API billing.
    """

    # Calculate the estimated cost using the model's rates.
    # input_tokens must contain non-cached input only.
    estimated_cost = estimate_model_cost(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_read_tokens=cached_read_tokens,
        cached_write_tokens=cached_write_tokens,
    )

    # Save the event and its estimated cost in SQLite.
    #
    # actual_cost_usd remains None because estimating a
    # request's cost does not prove that an API charge occurred.
    record_usage(
        run_id=run_id,
        task_id=task_id,
        provider=provider,
        model=model,
        agent_role=agent_role,
        access_type=access_type,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_read_tokens=cached_read_tokens,
        cached_write_tokens=cached_write_tokens,
        status=status,
        actual_cost_usd=None,
        estimated_cost_usd=float(estimated_cost),
        source_event_id=source_event_id,
    )

    # Return the calculated amount so other parts of our
    # application can display it or use it in reports.
    return estimated_cost
