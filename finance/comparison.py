"""Compare a policy-rate claim with a retrieved observation."""

from decimal import Decimal

from finance.observation import OfficialObservation
from finance.schemas import FinanceClaim


def compare_policy_rate(
    claim: FinanceClaim,
    observation: OfficialObservation | None,
) -> dict:
    """
    Perform a numerical comparison for an effective policy-rate claim.

    This function does not validate the source quote or authenticate
    the observation. The full workflow must perform extraction
    validation and obtain observations through the trusted adapter.
    """

    # This first comparison function supports historical rate levels.
    # Forecasts and announcements are different kinds of statements.
    if (
        claim.claim_type != "official_data"
        or claim.indicator != "policy_rate"
    ):
        return {
            "status": "needs_clarification",
            "explanation": (
                "This comparison supports historical policy-rate levels only."
            ),
        }

    if claim.stated_value is None or claim.reference_period is None:
        return {
            "status": "needs_clarification",
            "explanation": "The claim needs a value and reference date.",
        }

    # No observation does not mean the claim is wrong.
    if observation is None:
        return {
            "status": "insufficient_evidence",
            "explanation": "No official observation was supplied.",
        }

    # Check measurement identity before comparing numbers.
    if observation.indicator != claim.indicator:
        return {
            "status": "insufficient_evidence",
            "explanation": "The observation measures a different indicator.",
        }

    # Do not compare a claim about one date with another day's value.
    if observation.reference_period != claim.reference_period:
        return {
            "status": "insufficient_evidence",
            "explanation": "The observation applies to a different period.",
        }

    stated_value = Decimal(str(claim.stated_value))

    # For this first policy-rate comparison, require exact equality.
    # No undocumented rounding tolerance is applied.
    matches = stated_value == observation.value

    return {
        "status": "matches" if matches else "conflicts",
        "explanation": (
            f"Claim states {stated_value}% for {claim.reference_period}; "
            f"the supplied observation reports {observation.value}%."
        ),
    }