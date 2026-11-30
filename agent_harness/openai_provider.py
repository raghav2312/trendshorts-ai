
import json
import time

from openai import OpenAI

from agent_harness.providers import LLMResponse
from research.schemas import TrendResearchResult

from dotenv import load_dotenv

# Load the API key from the local .env file.
load_dotenv()

class OpenAIResearchProvider:
    """
    Connect OpenAI models to our common agent harness.

    The harness uses the same generate(task) interface
    regardless of which LLM provider we select.
    """

    def __init__(self, model: str):
        # Keep the model configurable for fair benchmarking.
        self.model = model

        # Client initialization is deferred until generate().
        # Importing the provider does not require an API key.
        self.client = None

    def generate(self, task: dict) -> LLMResponse:
        """
        Send a standardized trend-research task to OpenAI.

        Returns structured content and actual API token usage.
        """

        if self.client is None:
            # The SDK reads OPENAI_API_KEY from the environment.
            self.client = OpenAI(
                timeout=30.0,
                max_retries=0,
            )

        # The input is serialized consistently so we can later
        # send equivalent content to other LLM providers.
        task_json = json.dumps(
            task,
            ensure_ascii=False,
            sort_keys=True,
        )

        start = time.perf_counter()

        # Ask the LLM for a structured Pydantic response.
        # The API call is made only when generate() runs.
        response = self.client.responses.parse(
            model=self.model,
            instructions=(
                "You are a cautious YouTube trend research agent. "
                "Use only the supplied benchmark evidence. "
                "Video titles are not proof that their claims are true. "
                "Never invent video IDs or official announcements. "
                "Mark claims requiring independent fact-checking "
                "with needs_external_verification=true. "
                "Return a research proposal matching the schema."
            ),
            input=task_json,
            text_format=TrendResearchResult,
            max_output_tokens=1200,
            store=False,
        )

        elapsed = time.perf_counter() - start

        if response.output_parsed is None:
            raise ValueError(
                "The model returned no usable structured output."
            )

        # Extract API-reported usage, not estimated tokens.
        usage = response.usage

        if usage is None:
            input_tokens = None
            output_tokens = None
            cached_tokens = None
        else:
            input_tokens = usage.input_tokens
            output_tokens = usage.output_tokens

            details = usage.input_tokens_details
            cached_tokens = (
                details.cached_tokens if details else 0
            )

        return LLMResponse(
            provider="openai",
            model=self.model,
            content=response.output_parsed.model_dump(),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cached_input_tokens=cached_tokens,
            duration_seconds=elapsed,
            metadata={
                "response_id": response.id,
            },
        )
