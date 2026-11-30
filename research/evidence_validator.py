"""
addressing llm hallucinations; in this case invalid evidence
"""


from research.schemas import TrendResearchResult


class EvidenceValidationError(ValueError):
    """Raised when an agent references invalid evidence."""



def validate_evidence(
    result: TrendResearchResult,
    task: dict,
) -> None:
    """
    Verify that the agent references only supplied evidence.

    Collect all claim-level validation errors before raising.
    This does NOT establish whether claims are factually true.
    """

    videos = task["input_data"]["videos"]

    # IDs that actually exist in our input dataset.
    valid_video_ids = {
        video["id"] for video in videos
    }

    # Videos marked as verified official sources.
    official_video_ids = {
        video["id"]
        for video in videos
        if video.get("verified_official_source") is True
    }

    errors = []

    # Check every claim independently.
    for claim in result.claims:

        # Rule 1: Every claim needs at least one evidence reference.
        if not claim.evidence_video_ids:
            errors.append(
                f"Claim has no evidence references: {claim.claim!r}"
            )
            continue

        # Rule 2: Referenced video IDs must exist.
        unknown_ids = (
            set(claim.evidence_video_ids) - valid_video_ids
        )

        if unknown_ids:
            errors.append(
                f"Claim {claim.claim!r} references "
                f"unknown evidence IDs: {sorted(unknown_ids)}"
            )
            continue

        # Rule 3: Claims based on unverified videos must
        # explicitly require external verification.
        if not claim.needs_external_verification:
            if not set(claim.evidence_video_ids).issubset(
                official_video_ids
            ):
                errors.append(
                    f"Claim requires external verification: "
                    f"{claim.claim!r}. Referenced sources "
                    f"are not verified official evidence."
                )

    # IMPORTANT: This block is OUTSIDE the for loop.
    # Only raise after checking every claim.
    if errors:
        raise EvidenceValidationError("\n".join(errors))
