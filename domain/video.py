
"""
Shared data contracts for YouTube videos and their
historical engagement observations.
"""

from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
)


class Video(BaseModel):
    """
    Represents the identity and metadata of a YouTube video.

    Engagement statistics are stored separately.
    """

    model_config = ConfigDict(extra="forbid")

    video_id: str = Field(min_length=1)
    channel_id: str = Field(min_length=1)

    title: str = Field(min_length=1)
    channel_name: str

    description: str = ""

    published_at: AwareDatetime
    category_id: str


class VideoObservation(BaseModel):
    """
    Engagement statistics observed at a particular time.

    A single video can have multiple observations.
    """

    model_config = ConfigDict(extra="forbid")

    video_id: str = Field(min_length=1)

    collected_at: AwareDatetime

    # Market in which our discovery system found the video.
    # YouTube engagement counts themselves are not regional.
    region: str = Field(
        min_length=2,
        max_length=2,
    )

    # Engagement counts cannot be negative.
    views: int = Field(ge=0)

    # Some engagement statistics may be unavailable.
    likes: int | None = Field(default=None, ge=0)
    comments: int | None = Field(default=None, ge=0)
