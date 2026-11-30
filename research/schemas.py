"""
validating llm's response
the validator can reject the responses with missing fields, invalid confidence labels and/ or any unexpected extra fields
So its a structure based validator
"""


from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class ResearchClaim(BaseModel):
    """A claim proposed by an LLM with supporting evidence."""

    model_config = ConfigDict(extra="forbid")

    claim: str = Field(min_length=1)
    evidence_video_ids: list[str]
    confidence: Literal["high", "medium", "low"]
    needs_external_verification: bool


class TrendResearchResult(BaseModel):
    """Standard output format for every trend research agent."""

    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=1)
    short_title: str = Field(min_length=1)
    hook: str = Field(min_length=1)
    angle: str = Field(min_length=1)
    claims: list[ResearchClaim]
    risk_flags: list[str]


def validate_research_output(data: dict) -> TrendResearchResult:
    """Validate an LLM response against our common schema."""

    return TrendResearchResult.model_validate(data)
