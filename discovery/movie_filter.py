
"""
Identify likely movie-related videos using simple rules.

This is a baseline candidate filter, not a factual verifier.
"""

import re

# Words that commonly indicate movie-related content.
MOVIE_KEYWORDS = {
    "movie",
    "film",
    "trailer",
    "teaser",
    "cinema",
    "box office",
    "movie review",
    "movie trailer",
    "behind the scenes",
    "cast interview",
}


def is_movie_candidate(video: dict) -> bool:
    """
    Return True if the video looks movie-related.

    Expected input includes:
        title: str
        category_id: str (optional)

    This deliberately favors recall over precision.
    """

    title = str(video.get("title", "")).lower()

    # Film & Animation is YouTube category 1.
    # Category 24 (Entertainment) is broader, so we
    # should not automatically accept every video in it.
    category_id = str(video.get("category_id", ""))

    if category_id == "1":
        return True

    # Match whole words/phrases to avoid partial-word matches.
    for keyword in MOVIE_KEYWORDS:
        pattern = rf"\b{re.escape(keyword)}\b"

        if re.search(pattern, title):
            return True

    return False
