"""Compare an extracted percentage with its supporting quote."""

import re
from decimal import Decimal

from finance.schemas import FinanceClaim


# Recognize percentages such as:
# 2.4%
# 2.40 percent
# 2.4 per cent
# -0.5%
#
# The parentheses capture just the numeric part.
# IGNORECASE also accepts words such as "Percent".
PERCENTAGE_PATTERN = re.compile(
    r"(?<![\w.,+-])"
    r"(-?[0-9]+(?:\.[0-9]+)?)"
    r"\s*(?:%|percent\b|per\s+cent\b)",
    re.IGNORECASE,
)


def validate_stated_value(claim: FinanceClaim) -> dict:
    """
    Check that the quote contains one matching percentage.

    This does not establish which period the percentage belongs to,
    or whether the claim agrees with official data.
    """

    if claim.claim_type != "official_data":
        return {
            "status": "needs_clarification",
            "error": "This claim is not a supported historical data claim.",
        }

    if claim.stated_value is None:
        return {
            "status": "needs_clarification",
            "error": "The claim needs a stated percentage.",
        }

    # findall returns the captured number strings.
    #
    # Example:
    # "2.4% compared with 2.1%" -> ["2.4", "2.1"]
    matches = PERCENTAGE_PATTERN.findall(
        claim.supporting_quote
    )

    if len(matches) == 0:
        return {
            "status": "needs_clarification",
            "error": "No explicitly written percentage was found in the quote.",
        }

    if len(matches) > 1:
        return {
            "status": "needs_clarification",
            "error": (
                "The quote contains multiple percentages; "
                "their relationship needs clarification."
            ),
        }

    # Decimal compares decimal values without introducing
    # binary floating-point rounding during this comparison.
    #
    # Decimal("2.40") == Decimal("2.4") is True.
    quoted_value = Decimal(matches[0])

    # Convert the float to a string before creating a Decimal.
    extracted_value = Decimal(str(claim.stated_value))

    if quoted_value != extracted_value:
        return {
            "status": "failed",
            "error": (
                f"Extracted value {extracted_value} does not match "
                f"the quoted percentage {quoted_value}."
            ),
        }

    return {
        "status": "passed",
        "error": None,
    }