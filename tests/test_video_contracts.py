
import pytest

from pydantic import ValidationError

from domain.video import Video, VideoObservation


# Reusable synthetic video metadata.
@pytest.fixture
def video_data():
    return {
        "video_id": "test-video-001",
        "channel_id": "test-channel-001",
        "title": "Example Movie Trailer",
        "channel_name": "Example Studio",
        "description": "A fictional movie trailer.",
        "published_at": "2026-12-01T10:00:00Z",
        "category_id": "1",
    }


# Reusable synthetic engagement observation.
@pytest.fixture
def observation_data():
    return {
        "video_id": "test-video-001",
        "collected_at": "2026-12-01T11:00:00Z",
        "region": "CA",
        "views": 10000,
        "likes": 500,
        "comments": 100,
    }


def test_valid_video(video_data):
    """Valid video metadata should be accepted."""

    video = Video(**video_data)

    assert video.video_id == "test-video-001"
    assert video.channel_id == "test-channel-001"


def test_empty_channel_id_rejected(video_data):
    """Channel identity cannot be empty."""

    video_data["channel_id"] = ""

    with pytest.raises(ValidationError):
        Video(**video_data)


def test_valid_observation(observation_data):
    """Valid engagement statistics should be accepted."""

    observation = VideoObservation(**observation_data)

    assert observation.views == 10000
    assert observation.likes == 500


@pytest.mark.parametrize(
    "field",
    ["views", "likes", "comments"],
)
def test_negative_engagement_rejected(
    observation_data, field
):
    """Engagement statistics cannot be negative."""

    observation_data[field] = -100

    with pytest.raises(ValidationError):
        VideoObservation(**observation_data)


def test_missing_optional_statistics(observation_data):
    """Unavailable statistics should remain None, not zero."""

    del observation_data["likes"]
    del observation_data["comments"]

    observation = VideoObservation(**observation_data)

    assert observation.likes is None
    assert observation.comments is None


def test_timestamp_without_timezone_rejected(
    observation_data,
):
    """Observation timestamps must include a timezone."""

    observation_data["collected_at"] = (
        "2026-12-01T11:00:00"
    )

    with pytest.raises(ValidationError):
        VideoObservation(**observation_data)


def test_unknown_field_rejected(video_data):
    """Unexpected fields must not silently enter the contract."""

    video_data["unexpected_field"] = "invalid"

    with pytest.raises(ValidationError):
        Video(**video_data)


def test_invalid_region_length(observation_data):
    """Region codes must contain exactly two characters."""

    observation_data["region"] = "CAN"

    with pytest.raises(ValidationError):
        VideoObservation(**observation_data)
