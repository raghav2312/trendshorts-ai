
"""
Shared domain contracts for internal and external
evidence used by the research and verification agents.
"""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
    HttpUrl,
    model_validator,
)


class EvidenceChunk(BaseModel):
    """
    A traceable piece of information extracted from
    a video, metadata record, or external source.
    """

    model_config = ConfigDict(extra="forbid")

    evidence_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)

    source_type: Literal[
        "video_transcript",
        "video_scene",
        "youtube_metadata",
        "web_page",
    ]

    source_url: HttpUrl

    # The actual extracted information.
    content: str = Field(min_length=1)

    # Applicable to evidence extracted from videos.
    video_id: str | None = None

    start_seconds: float | None = Field(
        default=None, ge=0
    )

    end_seconds: float | None = Field(
        default=None, ge=0
    )

    # How this information was obtained.
    retrieved_by: str = Field(min_length=1)

    retrieved_at: AwareDatetime

    # Publication time may not always be available.
    published_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_video_evidence(self):
        """
        Video evidence requires a video ID.

        Transcript and scene evidence also require
        a valid timestamp range.
        """

        video_source_types = {
            "video_transcript",
            "video_scene",
            "youtube_metadata",
        }

        if self.source_type in video_source_types:
            if not self.video_id:
                raise ValueError(
                    "Video evidence requires a video ID."
                )

        if self.source_type in {
            "video_transcript",
            "video_scene",
        }:
            if (
                self.start_seconds is None
                or self.end_seconds is None
            ):
                raise ValueError(
                    "Video evidence requires timestamps."
                )

            if self.end_seconds < self.start_seconds:
                raise ValueError(
                    "End timestamp cannot precede "
                    "start timestamp."
                )

        return self


class Claim(BaseModel):
    """
    A proposition tracked throughout the
    independent verification workflow.
    """

    model_config = ConfigDict(extra="forbid")

    claim_id: str = Field(min_length=1)

    opportunity_id: str = Field(min_length=1)

    statement: str = Field(min_length=1)

    claim_type: Literal[
        "upload_metadata",
        "video_scene",
        "release_information",
        "cast_information",
        "fan_speculation",
        "other",
    ]

    # References to videos that inspired the claim.
    source_video_ids: list[str] = Field(
        default_factory=list
    )

    # References to actual retrieved evidence chunks.
    evidence_ids: list[str] = Field(
        default_factory=list
    )

    status: Literal[
        "pending",
        "verified",
        "refuted",
        "insufficient_evidence",
    ] = "pending"

    created_at: AwareDatetime

    @model_validator(mode="after")
    def validate_evidence_references(self):
        """
        A verified or refuted claim must reference
        at least one piece of evidence.

        This checks structure, not factual accuracy.
        """

        if self.status in {"verified", "refuted"}:
            if not self.evidence_ids:
                raise ValueError(
                    "Assessed claims require evidence."
                )

        return self
