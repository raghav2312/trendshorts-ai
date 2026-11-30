"""
Automated tests for testing evidence validator
"""
import json
from pathlib import Path

import pytest

from research.schemas import validate_research_output
from research.evidence_validator import (
    validate_evidence,
    EvidenceValidationError,
)


# Locate our benchmark input relative to the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
TASK_PATH = PROJECT_ROOT / "benchmarks" / "task_002" / "task.json"


@pytest.fixture
def task():
    """Load the same benchmark input used by all agents."""
    with TASK_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


@pytest.fixture
def valid_response():
    """Build an LLM response referencing valid, unverified evidence."""
    return {
        "topic": "Avengers: Doomsday",
        "short_title": "Why Doctor Doom Is Trending",
        "hook": "Several creators are discussing Doctor Doom.",
        "angle": "Explore online speculation without treating it as fact.",
        "claims": [
            {
                "claim": "Several video titles discuss Doctor Doom.",
                "evidence_video_ids": ["test-001", "test-002"],
                "confidence": "medium",
                "needs_external_verification": True,
            }
        ],
        "risk_flags": ["Fan speculation may be mistaken for news."],
    }


def test_valid_evidence(task, valid_response):
    """Known evidence IDs with cautious flags should pass."""
    result = validate_research_output(valid_response)

    validate_evidence(result, task)


def test_hallucinated_video_id(task, valid_response):
    """Reject evidence references that were never supplied."""
    valid_response["claims"][0]["evidence_video_ids"] = [
        "official-marvel-999"
    ]

    result = validate_research_output(valid_response)

    with pytest.raises(EvidenceValidationError):
        validate_evidence(result, task)


def test_missing_evidence_ids(task, valid_response):
    """Reject claims without any supporting video references."""
    valid_response["claims"][0]["evidence_video_ids"] = []

    result = validate_research_output(valid_response)

    with pytest.raises(EvidenceValidationError):
        validate_evidence(result, task)


def test_unverified_claim_marked_as_verified(task, valid_response):
    """Reject claims that skip verification for unverified sources."""
    valid_response["claims"][0][
        "needs_external_verification"
    ] = False

    result = validate_research_output(valid_response)

    with pytest.raises(EvidenceValidationError):
        validate_evidence(result, task)


def test_multiple_claims_checked(task, valid_response):
    """Validate every claim, not just the first one."""
    valid_response["claims"].append({
        "claim": "Marvel officially released a new trailer.",
        "evidence_video_ids": ["invented-id"],
        "confidence": "high",
        "needs_external_verification": False,
    })

    result = validate_research_output(valid_response)

    with pytest.raises(EvidenceValidationError):
        validate_evidence(result, task)


"""
Test multiple validation errors
"""

def test_reports_all_unverified_claims():
    """
    The validator must report every invalid claim,
    not just the first one.
    """
    from research.evidence_validator import (
        EvidenceValidationError,
        validate_evidence,
    )
    from research.schemas import TrendResearchResult

    # One supplied video, explicitly unverified.
    task = {
        "input_data": {
            "videos": [
                {
                    "id": "video-001",
                    "title": "Unverified Avengers trailer",
                    "verified_official_source": False,
                }
            ]
        }
    }

    # The LLM incorrectly treats three claims as verified.
    result = TrendResearchResult(
        topic="Avengers: Doomsday",
        short_title="Trailer Breakdown",
        hook="What are creators discussing?",
        angle="Explore unverified trailer claims.",
        claims=[
            {
                "claim": "Claim A",
                "evidence_video_ids": ["video-001"],
                "confidence": "high",
                "needs_external_verification": False,
            },
            {
                "claim": "Claim B",
                "evidence_video_ids": ["video-001"],
                "confidence": "medium",
                "needs_external_verification": False,
            },
            {
                "claim": "Claim C",
                "evidence_video_ids": ["video-001"],
                "confidence": "low",
                "needs_external_verification": False,
            },
        ],
        risk_flags=[],
    )

    # Capture the combined validation error.
    with pytest.raises(EvidenceValidationError) as exc_info:
        validate_evidence(result, task)

    error_message = str(exc_info.value)

    # All three errors must appear in the same exception.
    assert "Claim A" in error_message
    assert "Claim B" in error_message
    assert "Claim C" in error_message
