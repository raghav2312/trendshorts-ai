"""
inputs the task to llm in provided by groq
"""
import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

from agent_harness.providers import LLMResponse
from finance.schemas import FinanceExtraction
from finance.prompts import FINANCE_EXTRACTION_PROMPT


# Load credentials from the local .env file.
load_dotenv()


class GroqResearchProvider:
    """
    Run research tasks using a model hosted on GroqCloud.

    Uses the same generate(task) interface as our
    existing OpenAI and mock providers.
    """

    def __init__(self, model="openai/gpt-oss-20b"):
        self.model = model

        # Use Groq's OpenAI-compatible API endpoint.
        # Don't initialize the client until generate() runs.
        self.client = None

    def generate(self, task: dict) -> LLMResponse:
        """Generate a structured research proposal."""

        if self.client is None:
            self.client = OpenAI(
                api_key=os.environ["GROQ_API_KEY"],
                base_url="https://api.groq.com/openai/v1",
                timeout=30.0,
                max_retries=0,
            )

        # Every provider receives the same benchmark input.
        task_json = json.dumps(
            task,
            ensure_ascii=False,
            sort_keys=True,
        )


        # Derive the required output schema from Pydantic.
        schema = FinanceExtraction.model_json_schema()

        start = time.perf_counter()

        # Groq supports strict structured outputs for this model.
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": FINANCE_EXTRACTION_PROMPT,
                },
                {
                    "role": "user",
                    "content": task_json,
                },
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "finance_extraction",
                    "strict": True,
                    "schema": schema,
                },
            },
            max_completion_tokens=2000,
        )

        duration = time.perf_counter() - start

        # Extract the structured JSON response.
        content = response.choices[0].message.content

        if not content:
            raise ValueError(
                "Groq returned no extraction content."
            )

        # Decode the JSON response into a Python dictionary.
        extraction = json.loads(content)

        # Read actual token counts reported by Groq.
        usage = response.usage

        if usage is None:
            input_tokens = None
            output_tokens = None
            cached_tokens = None
        else:
            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens

            details = getattr(
                usage, "prompt_tokens_details", None
            )

            cached_tokens = (
                getattr(details, "cached_tokens", None)
                if details is not None
                else None
            )

        return LLMResponse(
            provider="groq",
            model=self.model,
            content=extraction,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cached_input_tokens=cached_tokens,
            duration_seconds=duration,
            metadata={
                "response_id": response.id,
            },
        )
