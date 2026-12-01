
"""
Configuration for TrendShorts AI's first content niche.

This limits discovery and production to movie-related
content without hardcoding any single franchise.
"""

MOVIE_NICHE = {
    "name": "movie_entertainment",

    # Types of videos we're interested in discovering.
    "content_types": [
        "official_trailer",
        "movie_announcement",
        "trailer_breakdown",
        "movie_news",
        "fan_theory",
    ],

    # Content that we don't want in Version 1.
    "excluded_content_types": [
        "music_video",
        "unrelated_gaming",
        "sports",
        "political_news",
    ],

    # Keep research and source verification separate.
    "verification_strategy": "hybrid_rag_web",

    # Never automatically reuse third-party movie footage.
    "allow_unlicensed_trailer_clips": False,

    # Publication must require human approval.
    "human_approval_required": True,

    # Target YouTube Short duration.
    "target_duration_seconds": 45,
}
