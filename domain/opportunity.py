
"""
Shared contract for potential short-form content
opportunities identified by the discovery engine.
"""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
)


class ContentOpportunity(BaseModel):
    """
    Represents a potential YouTube Short associated
    with a discovered movie topic.
    """

    model_config = ConfigDict(extra="forbid")

    opportunity_id: str = Field(min_length=1)

    topic_id: str = Field(min_length=1)

    # Working title, not the final published title.
    working_title: str = Field(min_length=1)

    # Proposed perspective or direction of the Short.
    angle: str = Field(min_length=1)

    content_type: Literal[
        "official_trailer",
        "movie_announcement",
        "trailer_breakdown",
        "movie_news",
        "fan_theory",
    ]

    # Videos that triggered this opportunity.
    # These are discovery inputs, not verified evidence.
    source_video_ids: list[str] = Field(
        min_length=1
    )

    # Scores will be calculated in G2.
    momentum_score: float | None = Field(
        default=None, ge=0, le=1
    )

    novelty_score: float | None = Field(
        default=None, ge=0, le=1
    )

    saturation_score: float | None = Field(
        default=None, ge=0, le=1
    )

    opportunity_score: float | None = Field(
        default=None, ge=0, le=1
    )

    # Selection status, not workflow execution status.
    status: Literal[
        "discovered",
        "shortlisted",
        "selected",
        "discarded",
    ] = "discovered"

    created_at: AwareDatetime
