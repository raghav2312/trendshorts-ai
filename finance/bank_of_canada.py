"""Retrieve policy-rate observations from the Bank of Canada."""

import json
from collections.abc import Callable
from datetime import date, datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

from pydantic import ValidationError

from finance.observation import OfficialObservation


POLICY_RATE_SERIES = "V39079"

BASE_URL = (
    "https://www.bankofcanada.ca/valet/observations/"
    f"{POLICY_RATE_SERIES}/json"
)


class OfficialDataError(RuntimeError):
    """An official source could not provide a usable response."""


def fetch_json(url: str) -> dict:
    """Make an HTTP request and decode its JSON response."""

    try:
        # Stop waiting after 20 seconds if the source does not respond.
        # The with block closes the response when we're finished.
        with urlopen(url, timeout=20) as response:
            payload = json.load(response)

    except (OSError, ValueError) as exc:
        # Network errors and invalid JSON become one application error.
        raise OfficialDataError(
            "Could not retrieve usable Bank of Canada data."
        ) from exc

    if not isinstance(payload, dict):
        raise OfficialDataError(
            "Expected a JSON object from the Bank of Canada."
        )

    return payload


def get_policy_rate(
    on: date,
    *,
    fetcher: Callable[[str], dict] = fetch_json,
) -> OfficialObservation | None:
    """
    Retrieve an observation for the exact requested date.

    Returns:
    - OfficialObservation when a usable observation exists.
    - None when no value is available for that date.

    Raises OfficialDataError for source or response-format problems.
    """

    # Request a single date rather than silently using today's value.
    query = urlencode({
        "start_date": on.isoformat(),
        "end_date": on.isoformat(),
    })

    url = f"{BASE_URL}?{query}"

    # Production uses fetch_json.
    # Tests can supply a fake function that returns fixture data.
    payload = fetcher(url)

    if not isinstance(payload, dict):
        raise OfficialDataError("Expected a JSON object.")

    rows = payload.get("observations")

    # A missing observations field is not the same as an empty list.
    # Missing field: unexpected response.
    # Empty list: valid response with no observations.
    if not isinstance(rows, list):
        raise OfficialDataError(
            "Response is missing a valid observations list."
        )

    matching_rows = []

    for row in rows:
        if not isinstance(row, dict):
            raise OfficialDataError("Malformed observation row.")

        if row.get("d") == on.isoformat():
            matching_rows.append(row)

    if not matching_rows:
        return None

    if len(matching_rows) > 1:
        raise OfficialDataError(
            "Multiple observations returned for the same date."
        )

    row = matching_rows[0]
    series_value = row.get(POLICY_RATE_SERIES)

    if series_value is None:
        return None

    if not isinstance(series_value, dict):
        raise OfficialDataError("Malformed policy-rate value.")

    raw_value = series_value.get("v")

    if raw_value is None or raw_value == "":
        return None

    try:
        # Pydantic converts the API's numeric string into Decimal
        # and validates the rest of the observation.
        return OfficialObservation(
            indicator="policy_rate",
            value=raw_value,
            unit="percent",
            reference_period=row["d"],
            source_name="Bank of Canada",
            source_url=url,
            series_id=POLICY_RATE_SERIES,
            retrieved_at=datetime.now(timezone.utc),
            method=(
                "Direct V39079 observation for the exact requested date; "
                "no calculation or carry-forward."
            ),
        )

    except ValidationError as exc:
        raise OfficialDataError(
            "The returned observation contains invalid data."
        ) from exc