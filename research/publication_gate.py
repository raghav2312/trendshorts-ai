"""
inspects whether a claim idea should move forward to pulication
Publication_ready value will still be False as human need to do factual correctness check
"""
from research.schemas import TrendResearchResult


def check_publication_readiness(
    content: dict,
) -> dict:
    """
    Assess whether a research proposal can proceed to publication.

    Conservative initial policy:
    - Every claim requiring external verification blocks publication.
    - This gate does not independently verify factual accuracy.
    - Human editorial review remains mandatory.
    """

    result = TrendResearchResult.model_validate(content)

    blocking_claims = [
        claim.claim
        for claim in result.claims
        if claim.needs_external_verification
    ]

    return {
        # No automated check can establish publication readiness
        # without verification and editorial review.
        "publication_ready": False,
        "requires_human_review": True,
        "unverified_claim_count": len(blocking_claims),
        "blocking_claims": blocking_claims,
        "reason": (
            "Unverified factual claims require investigation."
            if blocking_claims
            else "Independent source verification and "
                 "editorial review are not yet implemented."
        ),
    }
