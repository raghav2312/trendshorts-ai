
"""
Shared contracts for movie topics and their
relationships with discovered YouTube videos.
"""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
)


class Topic(BaseModel):
    """
    A canonical movie or franchise topic.

    Multiple videos can belong to the same topic.
    """

    model_config = ConfigDict(extra="forbid")

    topic_id: str = Field(min_length=1)

    canonical_name: str = Field(min_length=1)

    description: str = ""

    # Alternative names that may appear in video titles.
    aliases: list[str] = Field(default_factory=list)

    niche: str = "movie_entertainment"

    # Distinguish a specific movie from a broader franchise.
    topic_type: Literal["movie", "franchise"]

    created_at: AwareDatetime

    # Topic lifecycle will be calculated during G2.
    lifecycle: Literal[
        "unknown",
        "emerging",
        "accelerating",
        "sustained",
        "declining",
    ] = "unknown"


class TopicVideoLink(BaseModel):
    """
    Represents the relationship between a video
    and a movie topic.
    """

    model_config = ConfigDict(extra="forbid")

    topic_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)

    # Raw cosine similarity from normalized embeddings.
    # Cosine similarity ranges from -1 to +1.
    similarity_score: float | None = Field(
        default=None,
        ge=-1.0,
        le=1.0,
    )

    # Record how this relationship was identified.
    assignment_method: Literal[
        "keyword",
        "semantic",
        "llm",
        "manual",
    ]

    # A similarity match is initially only a candidate.
    assignment_status: Literal[
        "candidate",
        "accepted",
        "rejected",
    ] = "candidate"

    assigned_at: AwareDatetime
