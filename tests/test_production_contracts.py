
import pytest

from pydantic import ValidationError

from domain.production import (
    MediaAsset,
    StoryboardScene,
    Storyboard,
)


@pytest.fixture
def asset_data():
    """Synthetic AI-generated media asset."""

    return {
        "asset_id": "asset-001",
        "asset_type": "image",
        "artifact_uri": "artifacts/images/image001.png",
        "origin": "ai_generated",
        "provider": "mock_provider",
        "created_at": "2026-12-01T12:00:00Z",
    }


@pytest.fixture
def scene_data():
    """Synthetic storyboard scene."""

    return {
        "scene_id": "scene-001",
        "sequence": 1,
        "duration_seconds": 15.0,
        "narration": "An example movie announcement.",
        "visual_description": "Original animated graphics.",
        "claim_ids": ["claim-001"],
        "asset_ids": ["asset-001"],
    }


@pytest.fixture
def storyboard_data(scene_data):
    """A valid 45-second storyboard."""

    return {
        "storyboard_id": "storyboard-001",
        "opportunity_id": "opp-001",
        "title": "Example Movie Analysis",
        "scenes": [
            {
                **scene_data,
                "scene_id": f"scene-{i:03d}",
                "sequence": i,
            }
            for i in range(1, 4)
        ],
        "created_at": "2026-12-01T12:00:00Z",
    }


def test_valid_media_asset(asset_data):

    asset = MediaAsset(**asset_data)

    assert asset.asset_type == "image"
    assert asset.origin == "ai_generated"


def test_default_media_rights(asset_data):
    """New assets must not automatically receive approval."""

    asset = MediaAsset(**asset_data)

    assert asset.rights_status == "pending"
    assert asset.commercial_use_allowed is None


@pytest.mark.parametrize(
    "field, value",
    [
        ("asset_type", "document"),
        ("origin", "unknown"),
        ("rights_status", "published"),
        ("artifact_uri", ""),
    ],
)
def test_invalid_media_asset(asset_data, field, value):

    asset_data[field] = value

    with pytest.raises(ValidationError):
        MediaAsset(**asset_data)


def test_valid_storyboard_scene(scene_data):

    scene = StoryboardScene(**scene_data)

    assert scene.sequence == 1
    assert scene.duration_seconds == 15.0


@pytest.mark.parametrize(
    "duration",
    [0, -5, 61, float("inf"), float("nan")],
)
def test_invalid_scene_duration(scene_data, duration):

    scene_data["duration_seconds"] = duration

    with pytest.raises(ValidationError):
        StoryboardScene(**scene_data)


def test_invalid_scene_sequence(scene_data):

    scene_data["sequence"] = 0

    with pytest.raises(ValidationError):
        StoryboardScene(**scene_data)


def test_valid_storyboard(storyboard_data):

    storyboard = Storyboard(**storyboard_data)

    assert storyboard.status == "draft"
    assert storyboard.version == 1
    assert len(storyboard.scenes) == 3
    assert storyboard.total_duration_seconds == 45.0


@pytest.mark.parametrize("duration", [10.0, 20.0])
def test_valid_duration_boundaries(
    storyboard_data, duration
):
    """Both 30 and 60 seconds are permitted."""

    for scene in storyboard_data["scenes"]:
        scene["duration_seconds"] = duration

    storyboard = Storyboard(**storyboard_data)

    assert storyboard.total_duration_seconds == (
        duration * 3
    )


@pytest.mark.parametrize("duration", [5.0, 25.0])
def test_invalid_total_duration(
    storyboard_data, duration
):
    """Valid individual scenes can form an invalid video."""

    for scene in storyboard_data["scenes"]:
        scene["duration_seconds"] = duration

    with pytest.raises(ValidationError):
        Storyboard(**storyboard_data)


def test_empty_storyboard_rejected(storyboard_data):

    storyboard_data["scenes"] = []

    with pytest.raises(ValidationError):
        Storyboard(**storyboard_data)


def test_unordered_scenes_rejected(storyboard_data):

    storyboard_data["scenes"].reverse()

    with pytest.raises(ValidationError):
        Storyboard(**storyboard_data)


def test_duplicate_scene_ids_rejected(storyboard_data):

    storyboard_data["scenes"][1]["scene_id"] = (
        storyboard_data["scenes"][0]["scene_id"]
    )

    with pytest.raises(ValidationError):
        Storyboard(**storyboard_data)


def test_missing_scene_sequence_rejected(storyboard_data):

    storyboard_data["scenes"][2]["sequence"] = 4

    with pytest.raises(ValidationError):
        Storyboard(**storyboard_data)


@pytest.mark.parametrize(
    "field, value",
    [
        ("width", 1920),
        ("height", 1080),
    ],
)
def test_invalid_video_dimensions(
    storyboard_data, field, value
):

    storyboard_data[field] = value

    with pytest.raises(ValidationError):
        Storyboard(**storyboard_data)


def test_invalid_storyboard_version(storyboard_data):

    storyboard_data["version"] = 0

    with pytest.raises(ValidationError):
        Storyboard(**storyboard_data)
