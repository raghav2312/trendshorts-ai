"""
automates the evidence and schema based validation
"""
from agent_harness.providers import LLMProvider
import json
import time
from pathlib import Path

from pydantic import ValidationError

from research.schemas import validate_research_output
from research.evidence_validator import (
    EvidenceValidationError,
    validate_evidence,
)

from uuid import uuid4

from agent_harness.usage_tracker import (
    initialize_database,
    record_usage,
)

# Resolve paths relative to the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
TASK_PATH = PROJECT_ROOT / "benchmarks" / "task_002" / "task.json"


def run_research_task(task: dict, agent_response: dict) -> dict:
    """
    Execute the validation stages of one research benchmark.

    A real LLM provider will eventually generate agent_response.
    For now, we supply it directly to test our harness.
    """

    start = time.perf_counter()

    try:
        # Stage 1: Check the output's JSON structure.
        validated_result = validate_research_output(
            agent_response
        )

        # Stage 2: Verify evidence references and flags.
        validate_evidence(validated_result, task)

        status = "passed"
        error = None

    except (ValidationError, EvidenceValidationError) as exc:
        status = "failed"
        error = str(exc)

    # Record execution duration even when validation fails.
    duration = time.perf_counter() - start

    return {
        "task_id": task["task_id"],
        "status": status,
        "duration_seconds": round(duration, 6),
        "error": error,
    }



def execute_research_agent(
    task: dict,
    provider: LLMProvider,
    validator=None,
    agent_role: str = "trend_research",
) -> dict:
    """
    Invoke an LLM provider, validate its response, and log usage.

    Handles provider failures separately from validation failures.
    Cached input tokens are stored separately from uncached tokens.
    """

    # Generate the run ID before execution so even failures
    # receive a unique identifier.
    run_id = str(uuid4())

    # Measure the entire execution, including the provider call.
    start = time.perf_counter()

    try:
        # Call the provider exactly once.
        response = provider.generate(task)

    except Exception as exc:
        # Provider errors may occur after billable tokens are used.
        # Therefore token usage and cost remain unknown.
        total_duration = time.perf_counter() - start

        initialize_database()

        # Our current SQLite schema requires integer token values.
        # Zero is a placeholder here, NOT confirmed token usage.
        record_usage(
            run_id=run_id,
            task_id=task["task_id"],
            provider=type(provider).__name__,
            model="unknown",
            agent_role=agent_role,
            access_type="unknown",
            input_tokens=0,
            output_tokens=0,
            status="provider_failed",
            actual_cost_usd=None,
            estimated_cost_usd=None,
        )


        # Extract safe diagnostic information from API errors.
        # Avoid printing raw error bodies, request contents,
        # or credentials in logs.

        error_body = getattr(exc, "body", None)

        api_error_code = None

        if isinstance(error_body, dict):
            api_error_code = error_body.get("code")

            if api_error_code is None:
                nested_error = error_body.get("error", {})

                if isinstance(nested_error, dict):
                    api_error_code = nested_error.get("code")

        # HTTP status and machine-readable error code
        # help distinguish quota problems from rate limits.
        error_details = {
            "type": type(exc).__name__,
            "status_code": getattr(exc, "status_code", None),
            "api_error_code": api_error_code,
        }


        return {
            "run_id": run_id,
            "task_id": task["task_id"],
            "provider": type(provider).__name__,
            "model": None,
            "status": "provider_failed",
            "duration_seconds": round(total_duration, 6),
            "input_tokens": None,
            "output_tokens": None,
            "cached_input_tokens": None,
            "error": error_details,
        }

    # Validate the response schema and evidence references.
    # Use the supplied validator for finance tasks.
    # Existing TrendShorts calls keep using their original validator.
    selected_validator = (
        run_research_task if validator is None else validator
    )

    validation = selected_validator(
        task,
        response.content,
    )

    # Preserve the distinction between unknown and zero usage.
    # For real providers, missing usage is not a valid measurement.
    if response.provider != "mock" and (
        response.input_tokens is None
        or response.output_tokens is None
    ):
        return {
            "run_id": run_id,
            "task_id": task["task_id"],
            "provider": response.provider,
            "model": response.model,
            "status": "usage_unavailable",
            "duration_seconds": round(
                time.perf_counter() - start, 6
            ),
            "input_tokens": response.input_tokens,
            "output_tokens": response.output_tokens,
            "cached_input_tokens": response.cached_input_tokens,
            "error": "Provider did not report complete token usage.",
        }

    # The API's input-token count includes cached input.
    # Subtract cached input to prevent double-counting.
    total_input = response.input_tokens or 0
    cached_input = response.cached_input_tokens or 0
    uncached_input = total_input - cached_input

    if uncached_input < 0:
        raise ValueError(
            "Cached input tokens exceed total input tokens."
        )

    total_duration = time.perf_counter() - start

    # Initialize the database before saving the execution.
    initialize_database()

    # Record successful provider execution and validation result.
    record_usage(
        run_id=run_id,
        task_id=task["task_id"],
        provider=response.provider,
        model=response.model,
        agent_role=agent_role,
        access_type=(
            "mock" if response.provider == "mock" else "api"
        ),
        input_tokens=uncached_input,
        output_tokens=response.output_tokens or 0,
        cached_read_tokens=cached_input,
        status=validation["status"],
        actual_cost_usd=(
            0 if response.provider == "mock" else None
        ),
    )

    # Return standardized execution results.
    return {
        "run_id": run_id,
        "task_id": task["task_id"],
        "provider": response.provider,
        "model": response.model,
        "status": validation["status"],
        "duration_seconds": round(total_duration, 6),
        "input_tokens": response.input_tokens,
        "output_tokens": response.output_tokens,
        "cached_input_tokens": response.cached_input_tokens,
        "error": validation["error"],

        # Preserve the model's original structured output,
        # including claims, evidence IDs, and risk flags.
        # This is useful even when evidence validation fails.
        "content": response.content,
    }




if __name__ == "__main__":
    from agent_harness.providers import MockResearchProvider

    # Load the same benchmark specification for every provider.
    with TASK_PATH.open("r", encoding="utf-8") as file:
        task = json.load(file)

    # Mock provider simulates the LLM without an API call.
    provider = MockResearchProvider()

    # Run the agent through the complete validation pipeline.
    result = execute_research_agent(task, provider)

    print("\nBENCHMARK 002 â€” AGENT HARNESS RUN\n")
    print(json.dumps(result, indent=2))
