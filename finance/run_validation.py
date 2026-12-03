"""
Run the finance mock through the existing agent harness.

This checks extraction quality and records usage.
It does not retrieve official financial data.
"""

import json
from datetime import datetime
from functools import partial
from zoneinfo import ZoneInfo

from agent_harness.revision_controller import execute_with_one_revision
from finance.mock_provider import MockFinanceProvider, SAMPLE_TEXT
from finance.task_builder import build_finance_task
from finance.validator import validate_finance_output


def main():
    task = build_finance_task(
        text=SAMPLE_TEXT,
        source="Example supplied by user",
        source_date="2025-10-20",
    )

    provider = MockFinanceProvider()

    # Determine today's date in Toronto once for this run.
    # Both attempts must use the same date, even across midnight.
    as_of = datetime.now(
        ZoneInfo("America/Toronto")
    ).date()

    # Our harness calls validators with two arguments:
    # validator(task, content)
    #
    # Our finance validator also needs as_of.
    # partial creates a callable with that argument already supplied.
    finance_validator = partial(
        validate_finance_output,
        as_of=as_of,
    )

    result = execute_with_one_revision(
        task,
        provider,
        validator=finance_validator,
        agent_role="finance_claim_check",
    )

    # Print a compact view of the harness result.
    summary = {
        "status": result["status"],
        "attempt_count": len(result["attempts"]),
        "final_result": result["final_result"],
    }

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()