"""
Catpuring providers (agents) metadata for completing the task and tracking the token usage, latency, model name etc
"""
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class LLMResponse:
    """
    Standard response returned by every LLM provider.

    Token counts are optional because some providers may
    not expose all usage information.
    """

    provider: str
    model: str
    content: dict[str, Any]

    input_tokens: int | None = None
    output_tokens: int | None = None
    cached_input_tokens: int | None = None

    duration_seconds: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    """
    Common contract for OpenAI, Anthropic, Google, etc.

    Each adapter must implement generate().
    """

    def generate(self, task: dict[str, Any]) -> LLMResponse:
        ...


class MockResearchProvider:
    """
    Simulated LLM provider for testing the harness.

    It returns a fixed response without calling an API.
    """

    def generate(self, task: dict[str, Any]) -> LLMResponse:

        # Use the benchmark topic and its supplied evidence.
        videos = task["input_data"]["videos"]

        # Identify titles that explicitly mention Doctor Doom.
        matching_videos = [
            video for video in videos
            if "doctor doom" in video["title"].lower()
        ]

        # This mock requires at least one matching video.
        # Real LLM adapters will handle arbitrary topics.
        if not matching_videos:
            raise ValueError(
                "Mock provider requires Doctor Doom evidence."
            )

        evidence_ids = [
            video["id"] for video in matching_videos
        ]

        response = {
            "topic": task["topic"],
            "short_title": "Why Doctor Doom Is Trending",
            "hook": "Several creators are discussing Doctor Doom.",
            "angle": (
                "Explore the online discussion while clearly "
                "distinguishing speculation from confirmed news."
            ),
            "claims": [
                {
                    "claim": (
                        "Supplied video titles discuss Doctor Doom."
                    ),
                    "evidence_video_ids": evidence_ids,
                    "confidence": "medium",
                    "needs_external_verification": True,
                }
            ],
            "risk_flags": [
                "The supplied videos are not verified official sources."
            ],
        }

        return LLMResponse(
            provider="mock",
            model="mock-research-v1",
            content=response,

            # No LLM tokens were actually processed.
            input_tokens=0,
            output_tokens=0,
            cached_input_tokens=0,
            duration_seconds=0.0,
        )
