"""
We already have execute_research_agent() doing three important things: calling the provider, validating the response, and recording token usage in SQLite.

Rather than modifying that working function, we'll create a wrapper that invokes it at most twice.

Each invocation will get its own run_id, so we can measure the initial attempt and the revision independently.
"""


from copy import deepcopy

from agent_harness.research_runner import execute_research_agent


def execute_with_one_revision(
    task: dict,
    provider,
    **runner_options,
) -> dict:
    """
    Run an LLM research task with at most one revision.

    Each attempt uses execute_research_agent(), which records
    its own status, tokens, and execution details in SQLite.
    """

    # Attempt 1: Generate and validate the original proposal.
    first = execute_research_agent(task, provider, **runner_options)

    attempts = [first]

    # If the first attempt passed, no revision is necessary.
    if first["status"] == "passed":
        return {
            "status": "passed",
            "attempts": attempts,
            "final_result": first,
        }

    # Only validation failures are eligible for a revision.
    # Provider errors and missing token measurements are not.
    if first["status"] != "failed":
        return {
            "status": first["status"],
            "attempts": attempts,
            "final_result": first,
        }

    # A revision requires the original model's content.
    if not first.get("content"):
        return {
            "status": "failed",
            "attempts": attempts,
            "final_result": first,
        }

    # Avoid modifying the original task.
    revised_task = deepcopy(task)

    # Supply the rejected response and detailed feedback.
    revised_task["_validation_feedback"] = {
        "previous_content": first["content"],
        "errors": first["error"],
    }

    # Attempt 2: Ask the provider to correct its output.
    # Revision: use the SAME validator and tracking label.
    second = execute_research_agent(
        revised_task,
        provider,
        **runner_options,
    )

    attempts.append(second)

    # Return the final validation result.
    return {
        "status": second["status"],
        "attempts": attempts,
        "final_result": second,
    }
