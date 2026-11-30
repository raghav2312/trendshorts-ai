"""
Introducing categories; and filtering out music as shorts cannot be made on those vids. Later we'll integrate video caategory lists using youtube's api
"""
from integrations.trend_analyzer import calculate_view_growth


# YouTube video category IDs.
# These are broad uploader-selected categories,
# not an AI-generated classification of the topic.
CATEGORY_NAMES = {
    "10": "Music",
    "20": "Gaming",
    "22": "People & Blogs",
    "24": "Entertainment",
    "25": "News & Politics",
    "27": "Education",
    "28": "Science & Technology",
}


def get_ranked_videos(exclude_music=True, limit=10):
    """
    Rank videos by observed view growth, with optional filtering.

    Keeping category filtering separate from the analyzer
    means we preserve all the original observations.
    """

    # Reuse the existing growth calculations.
    videos = calculate_view_growth()

    ranked = []

    for video in videos:
        category_id = video.get("category_id")

        # Exclude music from the informational Shorts shortlist,
        # but retain it in the underlying snapshot dataset.
        if exclude_music and category_id == "10":
            continue

        # Unknown category IDs must not be mislabeled.
        video = {
            **video,
            "category": CATEGORY_NAMES.get(
                category_id, "Unknown"
            ),
        }

        ranked.append(video)

    return ranked[:limit]


if __name__ == "__main__":
    videos = get_ranked_videos()

    print("\nTOP NON-MUSIC VIDEOS\n")

    for rank, video in enumerate(videos, start=1):
        print(
            f"{rank}. {video['title']}\n"
            f"   Category: {video['category']}\n"
            f"   Views/hour: {video['views_per_hour']:,}\n"
        )
