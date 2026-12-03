"""
Define the structure of claims extracted from financial text.

These models validate the shape of the agent's output.
They do NOT establish whether a financial claim is true.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FinanceClaim(BaseModel):
    """One claim extracted from a supplied source."""

    model_config = ConfigDict(
        # Reject unexpected fields, such as an invented
        # "investment_recommendation" or "verified" field.
        extra="forbid",

        # Reject special numeric values such as infinity and NaN.
        allow_inf_nan=False,
    )

    # Identifies which supplied article or excerpt contains the claim.
    # Later, our validator will check that this ID actually exists.
    source_id: str = Field(min_length=1)

    # Exact text copied from the source.
    # Later, we will check that the agent did not invent or alter it.
    supporting_quote: str = Field(min_length=1)

    # Classifies the statement.
    # "official_data" means it is a candidate for comparison with
    # official statistics—not that it has already been verified.
    claim_type: Literal[
        "official_data",
        "official_announcement",
        "forecast",
        "opinion",
        "unsupported",
    ]

    # The two measurements supported by our first version.
    # None means the agent cannot identify a supported measurement.
    indicator: Literal[
        "policy_rate",
        "cpi_inflation_yoy",
    ] | None

    # The percentage stated in the source.
    # For example, 2.4% is stored as 2.4, not 0.024.
    stated_value: float | None

    # The period the claim refers to:
    # policy_rate      -> "2025-10-30"
    # cpi_inflation_yoy -> "2025-09"
    #
    # None preserves missing information instead of inventing a date.
    reference_period: str | None


class FinanceExtraction(BaseModel):
    """The complete structured response from the extraction agent."""

    model_config = ConfigDict(extra="forbid")

    # One source may contain multiple claims.
    # Pydantic validates every item using FinanceClaim.
    claims: list[FinanceClaim]