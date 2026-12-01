
import pytest

from pydantic import ValidationError

from domain.evidence import EvidenceChunk, Claim


@pytest.fixture
def evidence_data():
    """Synthetic timestamped video evidence."""

    return {
        "evidence_id": "ev-001",
        "source_id": "source-001",
        "source_type": "video_scene",
        "source_url": "https://www.youtube.com/watch?v=example",
        "content": "A damaged mask appears on screen.",
        "video_id": "video-001",
        "start_seconds": 15.0,
        "end_seconds": 20.0,
        "retrieved_by": "mock_provider",
        "retrieved_at": "2026-12-01T12:00:00Z",
    }


@pytest.fixture
def claim_data():
    """Synthetic claim awaiting independent verification."""

    return {
        "claim_id": "claim-001",
        "opportunity_id": "opp-001",
        "statement": "The trailer shows a damaged mask.",
        "claim_type": "video_scene",
        "source_video_ids": ["video-001"],
        "created_at": "2026-12-01T12:05:00Z",
    }


def test_valid_video_evidence(evidence_data):

    evidence = EvidenceChunk(**evidence_data)

    assert evidence.video_id == "video-001"
    assert evidence.start_seconds == 15.0
    assert evidence.end_seconds == 20.0


@pytest.mark.parametrize(
    "source_type",
    [
        "video_scene",
        "video_transcript",
        "youtube_metadata",
    ],
)
def test_missing_video_id_rejected(
    evidence_data, source_type
):
    """All video-derived evidence requires a video ID."""

    evidence_data["source_type"] = source_type
    del evidence_data["video_id"]

    with pytest.raises(ValidationError):
        EvidenceChunk(**evidence_data)


@pytest.mark.parametrize(
    "field",
    ["start_seconds", "end_seconds"],
)
@pytest.mark.parametrize(
    "source_type",
    ["video_scene", "video_transcript"],
)
def test_missing_timestamps_rejected(
    evidence_data, field, source_type
):
    """Scene and transcript evidence require both timestamps."""

    evidence_data["source_type"] = source_type
    del evidence_data[field]

    with pytest.raises(ValidationError):
        EvidenceChunk(**evidence_data)


def test_reversed_timestamp_range(evidence_data):
    """The end timestamp cannot precede the start."""

    evidence_data["start_seconds"] = 30.0
    evidence_data["end_seconds"] = 10.0

    with pytest.raises(ValidationError):
        EvidenceChunk(**evidence_data)


@pytest.mark.parametrize(
    "field",
    ["start_seconds", "end_seconds"],
)
def test_negative_timestamp_rejected(
    evidence_data, field
):

    evidence_data[field] = -5.0

    with pytest.raises(ValidationError):
        EvidenceChunk(**evidence_data)


def test_web_evidence_without_video_fields(evidence_data):
    """External web evidence does not require video timestamps."""

    evidence_data["source_type"] = "web_page"
    evidence_data["source_url"] = "https://example.com/news"

    del evidence_data["video_id"]
    del evidence_data["start_seconds"]
    del evidence_data["end_seconds"]

    evidence = EvidenceChunk(**evidence_data)

    assert evidence.video_id is None
    assert evidence.start_seconds is None
    assert evidence.end_seconds is None


def test_metadata_without_timestamps(evidence_data):
    """YouTube metadata requires a video ID but not timestamps."""

    evidence_data["source_type"] = "youtube_metadata"

    del evidence_data["start_seconds"]
    del evidence_data["end_seconds"]

    evidence = EvidenceChunk(**evidence_data)

    assert evidence.video_id == "video-001"
    assert evidence.start_seconds is None


def test_invalid_source_url(evidence_data):

    evidence_data["source_url"] = "not-a-url"

    with pytest.raises(ValidationError):
        EvidenceChunk(**evidence_data)


def test_empty_evidence_content(evidence_data):

    evidence_data["content"] = ""

    with pytest.raises(ValidationError):
        EvidenceChunk(**evidence_data)


def test_pending_claim_without_evidence(claim_data):
    """A newly proposed claim may not have evidence yet."""

    claim = Claim(**claim_data)

    assert claim.status == "pending"
    assert claim.evidence_ids == []


@pytest.mark.parametrize(
    "status",
    ["verified", "refuted"],
)
def test_assessed_claim_without_evidence_rejected(
    claim_data, status
):
    """A verified or refuted claim must reference evidence."""

    claim_data["status"] = status

    with pytest.raises(ValidationError):
        Claim(**claim_data)


@pytest.mark.parametrize(
    "status",
    ["verified", "refuted"],
)
def test_assessed_claim_with_evidence(
    claim_data, status
):

    claim_data["status"] = status
    claim_data["evidence_ids"] = ["ev-001"]

    claim = Claim(**claim_data)

    assert claim.status == status
    assert claim.evidence_ids == ["ev-001"]


def test_insufficient_evidence_without_references(
    claim_data,
):
    """Research may finish without finding relevant evidence."""

    claim_data["status"] = "insufficient_evidence"

    claim = Claim(**claim_data)

    assert claim.evidence_ids == []


def test_invalid_claim_type(claim_data):

    claim_data["claim_type"] = "unknown_type"

    with pytest.raises(ValidationError):
        Claim(**claim_data)


def test_invalid_claim_status(claim_data):

    claim_data["status"] = "published"

    with pytest.raises(ValidationError):
        Claim(**claim_data)
