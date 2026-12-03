"""
Run a finance check using a real extraction provider.

Without --execute, show the prepared task and exit.
With --execute, call the selected provider and run verification.
"""

import argparse
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from finance.task_builder import build_finance_task
from finance.workflow import run_finance_check


def main():
    # argparse converts terminal arguments into Python attributes.
    parser = argparse.ArgumentParser(
        description="Extract and check Canadian economic claims."
    )

    parser.add_argument(
        "--provider",
        choices=["openai", "groq"],
        required=True,
    )

    # Require an explicit model instead of silently choosing one.
    parser.add_argument("--model", required=True)

    parser.add_argument(
        "--claim",
        required=True,
        help="The original source text to check.",
    )

    parser.add_argument(
        "--source",
        default="pasted by user",
    )

    parser.add_argument(
        "--source-date",
        default=None,
        help="Optional publication date in YYYY-MM-DD format.",
    )

    # A flag: False when omitted, True when included.
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Make real provider and official-data requests.",
    )

    args = parser.parse_args()

    try:
        task = build_finance_task(
            text=args.claim,
            source=args.source,
            source_date=args.source_date,
        )

    except ValueError as exc:
        # Display invalid input as a command-line error.
        parser.error(str(exc))

    if not args.execute:
        # Preview mode makes no API calls or usage-database writes.
        print("Preview only. Add --execute to run.")
        print(json.dumps({
            "provider": args.provider,
            "model": args.model,
            "task": task,
        }, indent=2))
        return

    # Import and create the provider only after the preview gate.
    # These adapters load credentials from your local .env file.
    if args.provider == "openai":
        from agent_harness.openai_provider import OpenAIResearchProvider

        provider = OpenAIResearchProvider(model=args.model)

    else:
        from agent_harness.groq_provider import GroqResearchProvider

        provider = GroqResearchProvider(model=args.model)

    as_of = datetime.now(
        ZoneInfo("America/Toronto")
    ).date()

    report = run_finance_check(
        task,
        provider,
        as_of=as_of,
    )

    print(json.dumps(report, indent=2))

    extraction_status = report["extraction_run"]["status"]

    # Nonzero exit codes let scripts detect incomplete execution.
    if extraction_status == "needs_clarification":
        raise SystemExit(2)

    if extraction_status != "passed":
        raise SystemExit(1)

    # Extraction may pass while official evidence remains unavailable.
    if any(
        item["comparison"]["status"]
        not in {"matches", "conflicts"}
        for item in report["comparisons"]
    ):
        raise SystemExit(2)


if __name__ == "__main__":
    main()