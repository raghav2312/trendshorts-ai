
from agent_harness import revision_controller


def test_passed_response_does_not_retry(monkeypatch):
    """A valid first response should not trigger a revision."""

    calls = []

    def fake_execute(task, provider):
        calls.append(task)
        return {
            "status": "passed",
            "content": {"short_title": "Valid Short"},
            "error": None,
        }

    # Replace the real runner with our fake function.
    monkeypatch.setattr(
        revision_controller,
        "execute_research_agent",
        fake_execute,
    )

    result = revision_controller.execute_with_one_revision(
        {"task_id": "test-001"},
        provider=object(),
    )

    assert result["status"] == "passed"
    assert len(calls) == 1
    assert len(result["attempts"]) == 1


def test_invalid_response_gets_one_revision(monkeypatch):
    """A validation failure should trigger exactly one revision."""

    calls = []

    def fake_execute(task, provider):
        calls.append(task)

        if len(calls) == 1:
            return {
                "status": "failed",
                "content": {
                    "short_title": "Unverified Trailer"
                },
                "error": "Claim requires external verification.",
            }

        return {
            "status": "passed",
            "content": {
                "short_title": "What Creators Are Discussing"
            },
            "error": None,
        }

    monkeypatch.setattr(
        revision_controller,
        "execute_research_agent",
        fake_execute,
    )

    original_task = {"task_id": "test-002"}

    result = revision_controller.execute_with_one_revision(
        original_task,
        provider=object(),
    )

    assert result["status"] == "passed"
    assert len(calls) == 2
    assert len(result["attempts"]) == 2

    # The original task must remain unchanged.
    assert "_validation_feedback" not in original_task

    # The second attempt must receive validation feedback.
    feedback = calls[1]["_validation_feedback"]

    assert "requires external verification" in feedback["errors"]
    assert feedback["previous_content"]["short_title"] == (
        "Unverified Trailer"
    )


def test_provider_failure_does_not_retry(monkeypatch):
    """An API failure must not trigger a revision."""

    calls = []

    def fake_execute(task, provider):
        calls.append(task)
        return {
            "status": "provider_failed",
            "content": None,
            "error": {"type": "RateLimitError"},
        }

    monkeypatch.setattr(
        revision_controller,
        "execute_research_agent",
        fake_execute,
    )

    result = revision_controller.execute_with_one_revision(
        {"task_id": "test-003"},
        provider=object(),
    )

    assert result["status"] == "provider_failed"
    assert len(calls) == 1
    assert len(result["attempts"]) == 1
