
"""
Engine-independent contracts for short-form
video production and media provenance.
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


class MediaAsset(BaseModel):
    """
    Represents an individual media asset used
    during video production.
    """

    model_config = ConfigDict(extra="forbid")

    asset_id: str = Field(min_length=1)

    asset_type: Literal[
        "image",
        "video",
        "voiceover",
        "music",
        "sound_effect",
    ]

    # Location of the generated or acquired file.
    artifact_uri: str = Field(min_length=1)

    origin: Literal[
        "original",
        "ai_generated",
        "licensed",
        "public_domain",
        "third_party",
    ]

    # Original source, where applicable.
    source_url: HttpUrl | None = None

    provider: str | None = None

    license_name: str | None = None

    attribution: str | None = None

    # None means commercial usage has not been established.
    commercial_use_allowed: bool | None = None

    rights_status: Literal[
        "pending",
        "approved",
        "rejected",
    ] = "pending"

    created_at: AwareDatetime


class StoryboardScene(BaseModel):
    """
    Instructions for producing one scene.
    """

    model_config = ConfigDict(extra="forbid")

    scene_id: str = Field(min_length=1)

    # Position of the scene within the video.
    sequence: int = Field(ge=1)

    duration_seconds: float = Field(
        gt=0,
        le=60,
        allow_inf_nan=False,
    )

    narration: str = ""

    visual_description: str = Field(min_length=1)

    on_screen_text: str = ""

    # Claims referenced by this scene.
    claim_ids: list[str] = Field(
        default_factory=list
    )

    # Assets selected for this scene.
    asset_ids: list[str] = Field(
        default_factory=list
    )


class Storyboard(BaseModel):
    """
    Complete production blueprint for a Short.

    Independent of the video rendering engine.
    """

    model_config = ConfigDict(extra="forbid")

    storyboard_id: str = Field(min_length=1)

    opportunity_id: str = Field(min_length=1)

    version: int = Field(default=1, ge=1)

    title: str = Field(min_length=1)

    width: Literal[1080] = 1080
    height: Literal[1920] = 1920

    scenes: list[StoryboardScene] = Field(
        min_length=1
    )

    status: Literal[
        "draft",
        "ready_for_asset_review",
        "needs_revision",
    ] = "draft"

    created_at: AwareDatetime

    @property
    def total_duration_seconds(self) -> float:
        """Calculate duration from individual scenes."""

        return sum(
            scene.duration_seconds
            for scene in self.scenes
        )

    @model_validator(mode="after")
    def validate_storyboard(self):
        """Validate scene ordering and video duration."""

        sequences = [
            scene.sequence for scene in self.scenes
        ]

        expected = list(
            range(1, len(self.scenes) + 1)
        )

        if sequences != expected:
            raise ValueError(
                "Scenes must be ordered sequentially."
            )

        scene_ids = [
            scene.scene_id for scene in self.scenes
        ]

        if len(scene_ids) != len(set(scene_ids)):
            raise ValueError(
                "Duplicate scene IDs are not allowed."
            )

        if not 30 <= self.total_duration_seconds <= 60:
            raise ValueError(
                "Storyboard duration must be "
                "between 30 and 60 seconds."
            )

        return self
