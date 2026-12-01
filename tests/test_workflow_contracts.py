
from decimal import Decimal

import pytest

from pydantic import ValidationError

from domain.workflow import WorkflowRun, HumanApproval


@pytest.fixture
def workflow_data():
    """Synthetic workflow with a $0.10 budget."""

    return {
        "workflow_id": "workflow-001",
        "opportunity_id": "opp-001",
        "topic_id": "movie-001",
        "selected_video_ids": ["video-001"],
        "budget_limit_usd": "0.10",
        "created_at": "2026-12-01T12:00:00Z",
        "updated_at": "2026-12-01T12:00:00Z",
    }


@pytest.fixture
def approval_data():
    """Synthetic approval for a particular rendered video."""

    return {
        "approval_id": "approval-001",
        "workflow_id": "workflow-001",
        "storyboard_id": "storyboard-001",
        "storyboard_version": 1,
        "render_ref": "artifacts/short001.mp4",
        "artifact_sha256": "a" * 64,
        "reviewer_id": "reviewer-001",
        "decision": "approved",
        "reviewed_at": "2026-12-01T13:00:00Z",
    }


@pytest.fixture
def publication_ready_data(workflow_data):
    """Workflow containing all required publication references."""

    return {
        **workflow_data,
        "status": "ready_to_publish",
        "verified_evidence_packet_ref": "evidence-001",
        "storyboard_ref": "storyboard-001",
        "rights_review_ref": "rights-001",
        "render_ref": "artifacts/short001.mp4",
        "human_approval_ref": "approval-001",
    }


def test_valid_workflow(workflow_data):

    workflow = WorkflowRun(**workflow_data)

    assert workflow.status == "discovered"
    assert workflow.cost_consumed_usd == Decimal("0")
    assert workflow.attempt_counts == {}


def test_remaining_budget(workflow_data):

    workflow_data["cost_consumed_usd"] = "0.035"

    workflow = WorkflowRun(**workflow_data)

    assert workflow.budget_remaining_usd == Decimal("0.065")
    assert workflow.budget_exceeded is False


def test_budget_exhausted(workflow_data):

    workflow_data["cost_consumed_usd"] = "0.10"

    workflow = WorkflowRun(**workflow_data)

    assert workflow.budget_remaining_usd == Decimal("0")
    assert workflow.budget_exceeded is False


def test_budget_exceeded(workflow_data):
    """Actual overspending must still be recorded."""

    workflow_data["cost_consumed_usd"] = "0.15"

    workflow = WorkflowRun(**workflow_data)

    assert workflow.budget_exceeded is True
    assert workflow.budget_remaining_usd == Decimal("0")
    assert workflow.cost_consumed_usd == Decimal("0.15")


@pytest.mark.parametrize(
    "field",
    ["budget_limit_usd", "cost_consumed_usd"],
)
def test_negative_budget_values(workflow_data, field):

    workflow_data[field] = "-0.01"

    with pytest.raises(ValidationError):
        WorkflowRun(**workflow_data)


def test_negative_attempt_count(workflow_data):

    workflow_data["attempt_counts"] = {
        "research": -1
    }

    with pytest.raises(ValidationError):
        WorkflowRun(**workflow_data)


def test_valid_attempt_counts(workflow_data):

    workflow_data["attempt_counts"] = {
        "research": 2,
        "verification": 1,
    }

    workflow = WorkflowRun(**workflow_data)

    assert workflow.attempt_counts["research"] == 2


def test_invalid_workflow_timestamp(workflow_data):

    workflow_data["updated_at"] = (
        "2026-12-01T11:00:00Z"
    )

    with pytest.raises(ValidationError):
        WorkflowRun(**workflow_data)


def test_invalid_workflow_status(workflow_data):

    workflow_data["status"] = "random_status"

    with pytest.raises(ValidationError):
        WorkflowRun(**workflow_data)


def test_empty_selected_videos(workflow_data):

    workflow_data["selected_video_ids"] = []

    with pytest.raises(ValidationError):
        WorkflowRun(**workflow_data)


def test_publication_references_present(
    publication_ready_data,
):
    """All required references satisfy structural validation."""

    workflow = WorkflowRun(**publication_ready_data)

    assert workflow.status == "ready_to_publish"


@pytest.mark.parametrize(
    "field",
    [
        "verified_evidence_packet_ref",
        "storyboard_ref",
        "rights_review_ref",
        "render_ref",
        "human_approval_ref",
    ],
)
def test_missing_publication_requirement(
    publication_ready_data, field
):
    """Every required publication reference must exist."""

    del publication_ready_data[field]

    with pytest.raises(ValidationError):
        WorkflowRun(**publication_ready_data)


def test_valid_human_approval(approval_data):

    approval = HumanApproval(**approval_data)

    assert approval.decision == "approved"
    assert len(approval.artifact_sha256) == 64


@pytest.mark.parametrize(
    "invalid_hash",
    [
        "a" * 63,
        "a" * 65,
        "z" * 64,
    ],
)
def test_invalid_artifact_hash(
    approval_data, invalid_hash
):

    approval_data["artifact_sha256"] = invalid_hash

    with pytest.raises(ValidationError):
        HumanApproval(**approval_data)


def test_invalid_approval_decision(approval_data):

    approval_data["decision"] = "published"

    with pytest.raises(ValidationError):
        HumanApproval(**approval_data)


def test_invalid_approved_version(approval_data):

    approval_data["storyboard_version"] = 0

    with pytest.raises(ValidationError):
        HumanApproval(**approval_data)


def test_approval_is_frozen(approval_data):
    """Existing approval records cannot be reassigned."""

    approval = HumanApproval(**approval_data)

    with pytest.raises(ValidationError):
        approval.decision = "rejected"
