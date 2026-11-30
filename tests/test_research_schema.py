"""
automating the validator tests
"""
import pytest
from pydantic import ValidationError

from research.schemas import validate_research_output


@pytest.fixture
def valid_response():
    """Return an example of a correctly structured LLM response."""

    return {
        "topic": "Avengers: Doomsday",
        "short_title": "Why Everyone Is Talking About Doctor Doom",
        "hook": "Several creators are discussing Doctor Doom.",
        "angle": "Explore the online discussion without presenting theories as facts.",
        "claims": [
            {
                "claim": "Multiple creators are discussing Doctor Doom.",
                "evidence_video_ids": ["test-001", "test-002"],
                "confidence": "medium",
                "needs_external_verification": True,
            }
        ],
        "risk_flags": [
            "Video titles are not verified official sources."
        ],
    }


def test_valid_response(valid_response):
    """A correctly structured response should pass validation."""

    result = validate_research_output(valid_response)

    assert result.topic == "Avengers: Doomsday"
    assert len(result.claims) == 1


def test_missing_required_field(valid_response):
    """Reject a response that omits a required field."""

    del valid_response["hook"]

    with pytest.raises(ValidationError):
        validate_research_output(valid_response)


def test_invalid_confidence(valid_response):
    """Reject confidence labels outside our allowed values."""

    valid_response["claims"][0]["confidence"] = "very high"

    with pytest.raises(ValidationError):
        validate_research_output(valid_response)


def test_unexpected_field(valid_response):
    """Reject fields that aren't part of the agreed schema."""

    valid_response["invented_field"] = "extra information"

    with pytest.raises(ValidationError):
        validate_research_output(valid_response)


def test_empty_title(valid_response):
    """Reject a blank Short title."""

    valid_response["short_title"] = ""

    with pytest.raises(ValidationError):
        validate_research_output(valid_response)


def test_missing_claim_property(valid_response):
    """Reject claims without the required verification flag."""

    del valid_response["claims"][0]["needs_external_verification"]

    with pytest.raises(ValidationError):
        validate_research_output(valid_response)
