
import pytest

from pydantic import ValidationError

from domain.topic import Topic, TopicVideoLink


@pytest.fixture
def topic_data():
    """Synthetic movie metadata."""

    return {
        "topic_id": "movie-001",
        "canonical_name": "Example Movie",
        "description": "A fictional superhero movie.",
        "aliases": ["Example Film", "EM"],
        "niche": "movie_entertainment",
        "topic_type": "movie",
        "created_at": "2026-12-01T10:00:00Z",
    }


@pytest.fixture
def link_data():
    """Synthetic relationship between a video and a topic."""

    return {
        "topic_id": "movie-001",
        "video_id": "video-001",
        "similarity_score": 0.75,
        "assignment_method": "semantic",
        "assigned_at": "2026-12-01T11:00:00Z",
    }


def test_valid_topic(topic_data):
    """Valid movie metadata should be accepted."""

    topic = Topic(**topic_data)

    assert topic.topic_id == "movie-001"
    assert topic.canonical_name == "Example Movie"
    assert topic.lifecycle == "unknown"


def test_empty_canonical_name_rejected(topic_data):

    topic_data["canonical_name"] = ""

    with pytest.raises(ValidationError):
        Topic(**topic_data)


def test_invalid_topic_type(topic_data):

    topic_data["topic_type"] = "sports"

    with pytest.raises(ValidationError):
        Topic(**topic_data)


def test_invalid_lifecycle(topic_data):

    topic_data["lifecycle"] = "viral"

    with pytest.raises(ValidationError):
        Topic(**topic_data)


def test_valid_topic_video_link(link_data):

    link = TopicVideoLink(**link_data)

    assert link.similarity_score == 0.75
    assert link.assignment_status == "candidate"


@pytest.mark.parametrize("score", [-1.0, -0.5, 0.0, 1.0])
def test_valid_cosine_similarity(link_data, score):
    """Negative cosine similarity is also mathematically valid."""

    link_data["similarity_score"] = score

    link = TopicVideoLink(**link_data)

    assert link.similarity_score == score


@pytest.mark.parametrize("score", [-1.1, 1.1])
def test_invalid_cosine_similarity(link_data, score):
    """Cosine similarity must remain between -1 and +1."""

    link_data["similarity_score"] = score

    with pytest.raises(ValidationError):
        TopicVideoLink(**link_data)


def test_manual_assignment_without_similarity(link_data):
    """Manual assignments do not require embedding scores."""

    link_data["assignment_method"] = "manual"
    link_data["assignment_status"] = "accepted"
    del link_data["similarity_score"]

    link = TopicVideoLink(**link_data)

    assert link.similarity_score is None
    assert link.assignment_status == "accepted"


def test_invalid_assignment_method(link_data):

    link_data["assignment_method"] = "random"

    with pytest.raises(ValidationError):
        TopicVideoLink(**link_data)


def test_invalid_assignment_status(link_data):

    link_data["assignment_status"] = "verified"

    with pytest.raises(ValidationError):
        TopicVideoLink(**link_data)
