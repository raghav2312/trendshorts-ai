"""Define the data we retain for an official economic observation."""

import re
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)


class OfficialObservation(BaseModel):
    """
    A normalized official value with its source information.

    This model validates structure and dates.
    It does not prove that a URL or value is authentic.
    Our source adapters will be responsible for retrieving them.
    """

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        frozen=True,
    )

    indicator: Literal[
        "policy_rate",
        "cpi_inflation_yoy",
    ]

    # Decimal preserves decimal values without binary float rounding.
    # Source adapters should construct it from strings where possible.
    value: Decimal

    # Both supported indicators are expressed as percentages.
    unit: Literal["percent"]

    # The period the official observation applies to.
    # This may differ from the date on which we retrieved it.
    reference_period: str

    source_name: str = Field(min_length=1)
    source_url: HttpUrl

    # Identifies the official dataset or series used.
    series_id: str = Field(min_length=1)

    # Requires a timestamp that includes timezone information.
    retrieved_at: AwareDatetime

    # Record whether the value was published directly or calculated.
    # For a calculation, document the formula and inputs here.
    method: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_reference_period(self):
        """
        Validate the period after individual fields are parsed.

        We need both indicator and reference_period, so this is
        a model-level check rather than a single-field check.
        """

        is_monthly = self.indicator == "cpi_inflation_yoy"

        pattern = (
            r"[0-9]{4}-[0-9]{2}"
            if is_monthly
            else r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
        )

        if re.fullmatch(pattern, self.reference_period) is None:
            raise ValueError(
                "Reference period format does not match the indicator."
            )

        # Monthly periods need a temporary day for calendar parsing.
        calendar_value = (
            self.reference_period + "-01"
            if is_monthly
            else self.reference_period
        )

        # Raises ValueError for impossible dates such as February 30.
        date.fromisoformat(calendar_value)

        # An after-validator must return the validated model.
        return self