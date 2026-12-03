"""
Shared interfaces for extraction providers.

This module defines how providers communicate with the harness.
Finance-specific prompts and mock responses belong elsewhere.
"""

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class LLMResponse:
    """A provider's structured response and execution metadata."""

    provider: str
    model: str
    content: dict[str, Any]

    # None means usage is unknown.
    # Zero means we know no tokens were consumed.
    input_tokens: int | None = None
    output_tokens: int | None = None
    cached_input_tokens: int | None = None

    duration_seconds: float | None = None

    # Each response gets its own metadata dictionary.
    # This avoids sharing one mutable dictionary across responses.
    metadata: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    """
    Describe the interface expected by the harness.

    Any object with a compatible generate() method can act
    as a provider. It does not need to inherit from this class.
    """

    def generate(self, task: dict[str, Any]) -> LLMResponse:
        ...