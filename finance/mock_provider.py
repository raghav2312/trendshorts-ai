"""
Simulate an extraction agent for our specific example.

This mock returns a predetermined response.
It does not understand arbitrary text or verify financial facts.
"""

from agent_harness.providers import LLMResponse

from finance.schemas import FinanceClaim, FinanceExtraction


# The mock supports this exact example only.
SAMPLE_TEXT = "Canada's annual inflation was 2.4% in September 2025."


class MockFinanceProvider:
    """Use the same generate(task) interface as our real providers."""

    def generate(self, task: dict) -> LLMResponse:
        # Read the evidence prepared by our task builder.
        sources = task["input_data"]["sources"]

        # Restrict this mock to one source.
        # This prevents it from silently ignoring additional evidence.
        if len(sources) != 1:
            raise ValueError("This mock expects exactly one source.")

        source = sources[0]

        # Never return our fixed extraction for unrelated text.
        if source["text"] != SAMPLE_TEXT:
            raise ValueError(
                "This mock only supports the predefined sample text."
            )

        # Construct one structured claim.
        # Pydantic checks field types and allowed Literal values here.
        claim = FinanceClaim(
            source_id=source["id"],
            supporting_quote=source["text"],
            claim_type="official_data",
            indicator="cpi_inflation_yoy",
            stated_value=2.4,
            reference_period="2025-09",
        )

        # Wrap the claim in the response structure we defined earlier.
        extraction = FinanceExtraction(
            claims=[claim],
        )

        # Return the common response format used by our agent harness.
        return LLMResponse(
            provider="mock",
            model="mock-finance-v1",

            # Convert the Pydantic object into a Python dictionary.
            content=extraction.model_dump(),

            # No model was called, so token usage really is zero.
            input_tokens=0,
            output_tokens=0,
            cached_input_tokens=0,
        )


if __name__ == "__main__":
    import json

    from finance.task_builder import build_finance_task

    # Step 1: Prepare the input.
    task = build_finance_task(
        text=SAMPLE_TEXT,
        source="Example supplied by user",
        source_date="2025-10-20",
    )

    # Step 2: Create the simulated provider.
    provider = MockFinanceProvider()

    # Step 3: Get its predetermined extraction.
    response = provider.generate(task)

    # Step 4: Display the extracted fields.
    print(json.dumps(response.content, indent=2))