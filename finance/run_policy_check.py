"""
Demonstrate the complete policy-rate workflow.

Extraction: predetermined mock response.
Official observation: live Bank of Canada API.
Comparison: our application code.
"""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from agent_harness.providers import LLMResponse
from finance.schemas import FinanceClaim, FinanceExtraction
from finance.task_builder import build_finance_task
from finance.workflow import run_finance_check


SAMPLE_TEXT = (
    "Canada's policy rate was 2.25% on 2025-10-30."
)


class DemoPolicyProvider:
    """Return a fixed extraction for this specific demonstration."""

    def generate(self, task: dict) -> LLMResponse:
        sources = task["input_data"]["sources"]

        # Do not silently return this extraction for unrelated inputs.
        if len(sources) != 1 or sources[0]["text"] != SAMPLE_TEXT:
            raise ValueError(
                "This demo provider supports only SAMPLE_TEXT."
            )

        source = sources[0]

        claim = FinanceClaim(
            source_id=source["id"],
            supporting_quote=source["text"],
            claim_type="official_data",
            indicator="policy_rate",
            stated_value=2.25,
            reference_period="2025-10-30",
        )

        extraction = FinanceExtraction(claims=[claim])

        return LLMResponse(
            provider="mock",
            model="policy-demo-v1",
            content=extraction.model_dump(),
            input_tokens=0,
            output_tokens=0,
            cached_input_tokens=0,
        )


def main():
    task = build_finance_task(
        text=SAMPLE_TEXT,
        source="Illustrative policy-rate claim",
    )

    # Use one consistent date throughout this workflow.
    as_of = datetime.now(
        ZoneInfo("America/Toronto")
    ).date()

    # We do not supply rate_lookup here.
    # Therefore the workflow uses its default: the real API adapter.
    report = run_finance_check(
        task,
        DemoPolicyProvider(),
        as_of=as_of,
    )

    print("Extraction: mock | Official-data lookup: live")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()