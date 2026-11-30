"""
verifying claims using external verification
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class VerifiedSource(BaseModel):
    """Evidence retrieved from an external source."""

    model_config = ConfigDict(extra="forbid")

    url: str
    title: str
    excerpt: str


class ClaimVerification(BaseModel):
    """Assessment of one research claim."""

    model_config = ConfigDict(extra="forbid")

    claim: str

    status: Literal[
        "verified",
        "refuted",
        "insufficient_evidence",
    ]

    supporting_sources: list[VerifiedSource] = Field(
        default_factory=list
    )

    explanation: str


class VerificationReport(BaseModel):
    """Results from the independent verification stage."""

    model_config = ConfigDict(extra="forbid")

    topic: str
    claims: list[ClaimVerification]
