import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agent_harness.groq_provider import GroqResearchProvider
from agent_harness.openai_provider import OpenAIResearchProvider
from finance.mock_provider import MockFinanceProvider, SAMPLE_TEXT
from finance.prompts import FINANCE_EXTRACTION_PROMPT
from finance.schemas import FinanceExtraction
from finance.task_builder import build_finance_task


@pytest.mark.parametrize("provider_name", ["openai", "groq"])
@pytest.mark.parametrize("with_feedback", [False, True])
def test_finance_request_and_usage(provider_name, with_feedback):
    task = build_finance_task(text=SAMPLE_TEXT)

    if with_feedback:
        task["_validation_feedback"] = {
            "previous_content": {"claims": []},
            "errors": "The extraction must contain at least one claim.",
        }

    expected_content = MockFinanceProvider().generate(task).content

    # Mock creates a fake client whose method calls we can inspect.
    # Assigning it prevents generate() from creating a real API client.
    fake_client = Mock()

    if provider_name == "openai":
        provider = OpenAIResearchProvider(model="test-model")

        # SimpleNamespace creates an object with dot-access fields,
        # similar to the response objects returned by the SDK.
        fake_client.responses.parse.return_value = SimpleNamespace(
            id="test-response",
            output_parsed=FinanceExtraction.model_validate(
                expected_content
            ),
            usage=SimpleNamespace(
                input_tokens=100,
                output_tokens=40,
                input_tokens_details=SimpleNamespace(cached_tokens=20),
            ),
        )

    else:
        provider = GroqResearchProvider(model="test-model")

        fake_client.chat.completions.create.return_value = SimpleNamespace(
            id="test-response",
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps(expected_content)
                    )
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=100,
                completion_tokens=40,
                prompt_tokens_details=SimpleNamespace(cached_tokens=20),
            ),
        )

    provider.client = fake_client
    result = provider.generate(task)

    assert result.content == expected_content
    assert result.provider == provider_name
    assert result.input_tokens == 100
    assert result.output_tokens == 40
    assert result.cached_input_tokens == 20

    if provider_name == "openai":
        fake_client.responses.parse.assert_called_once()

        # Inspect the named arguments passed to the fake API method.
        request = fake_client.responses.parse.call_args.kwargs

        assert request["instructions"] == FINANCE_EXTRACTION_PROMPT
        assert request["text_format"] is FinanceExtraction
        sent_task = json.loads(request["input"])

    else:
        fake_client.chat.completions.create.assert_called_once()
        request = fake_client.chat.completions.create.call_args.kwargs

        assert request["messages"][0]["content"] == FINANCE_EXTRACTION_PROMPT
        assert (
            request["response_format"]["json_schema"]["schema"]
            == FinanceExtraction.model_json_schema()
        )

        sent_task = json.loads(request["messages"][1]["content"])

    # Includes revision feedback when supplied.
    assert sent_task == task