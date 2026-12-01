
import pytest

from pydantic import ValidationError

from domain.opportunity import ContentOpportunity


@pytest.fixture
def opportunity_data():
    """Synthetic content opportunity."""

    return {
        "opportunity_id": "opportunity-001",
        "topic_id": "movie-001",
        "working_title": "Three Details You Missed",
        "angle": "Analysis of a fictional movie trailer",
        "content_type": "trailer_breakdown",
        "source_video_ids": ["video-001", "video-002"],
        "created_at": "2026-12-01T12:00:00Z",
    }


def test_valid_opportunity(opportunity_data):
    """A newly discovered opportunity should be accepted."""

    opportunity = ContentOpportunity(**opportunity_data)

    assert opportunity.status == "discovered"
    assert len(opportunity.source_video_ids) == 2


def test_default_scores_are_none(opportunity_data):
    """Uncalculated scores must not be treated as zero."""

    opportunity = ContentOpportunity(**opportunity_data)

    assert opportunity.momentum_score is None
    assert opportunity.novelty_score is None
    assert opportunity.saturation_score is None
    assert opportunity.opportunity_score is None


def test_empty_source_videos_rejected(opportunity_data):
    """An opportunity must reference at least one source video."""

    opportunity_data["source_video_ids"] = []

    with pytest.raises(ValidationError):
        ContentOpportunity(**opportunity_data)


def test_invalid_content_type(opportunity_data):

    opportunity_data["content_type"] = "gaming"

    with pytest.raises(ValidationError):
        ContentOpportunity(**opportunity_data)


@pytest.mark.parametrize(
    "field",
    [
        "momentum_score",
        "novelty_score",
        "saturation_score",
        "opportunity_score",
    ],
)
@pytest.mark.parametrize("score", [-0.1, 1.1])
def test_invalid_scores(opportunity_data, field, score):
    """All normalized scores must be between 0 and 1."""

    opportunity_data[field] = score

    with pytest.raises(ValidationError):
        ContentOpportunity(**opportunity_data)


@pytest.mark.parametrize("score", [0.0, 0.5, 1.0])
def test_valid_opportunity_scores(opportunity_data, score):

    opportunity_data["opportunity_score"] = score

    opportunity = ContentOpportunity(**opportunity_data)

    assert opportunity.opportunity_score == score


def test_invalid_status(opportunity_data):
    """Publishing is not an opportunity selection status."""

    opportunity_data["status"] = "published"

    with pytest.raises(ValidationError):
        ContentOpportunity(**opportunity_data)


def test_empty_topic_id_rejected(opportunity_data):

    opportunity_data["topic_id"] = ""

    with pytest.raises(ValidationError):
        ContentOpportunity(**opportunity_data)
