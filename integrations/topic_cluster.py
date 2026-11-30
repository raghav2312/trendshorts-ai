"""
Grouping related topic patterns and creating new ones
"""
import re
from collections import defaultdict

from integrations.category_ranker import get_ranked_videos


# Initial known topic patterns.
# These are manually defined baseline rules, not AI classification.
TOPIC_PATTERNS = {
    "Avengers: Doomsday": [
        r"\bavengers\b.*\bdoomsday\b",
        r"\bdoomsday\b",
        r"\bdoctor doom\b",
    ],
    "Final Life": [
        r"\bfinal life\b",
    ],
    "Hollow Knight: Silksong": [
        r"\bsilksong\b",
    ],
}


def identify_topic(title):
    """
    Match a video title to a known topic.

    Videos that don't match are kept as individual topics
    instead of being incorrectly grouped together.
    """

    for topic, patterns in TOPIC_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, title, re.IGNORECASE):
                return topic

    return title


def cluster_trending_videos():
    """
    Group related videos and summarize their growth.

    The combined growth rate represents videos in our
    sample, not all YouTube activity for that topic.
    """

    # None means no result limit; exclude music for now.
    videos = get_ranked_videos(
        exclude_music=True,
        limit=None,
    )

    clusters = defaultdict(list)

    # Group videos by their identified topic.
    for video in videos:
        topic = identify_topic(video["title"])
        clusters[topic].append(video)

    results = []

    for topic, topic_videos in clusters.items():

        # Count distinct creators rather than assuming
        # multiple videos represent independent sources.
        channels = {
            video["channel"]
            for video in topic_videos
            if video.get("channel")
        } if all(
            "channel" in video for video in topic_videos
        ) else set()

        # Sum observed velocity over tracked videos.
        # This is NOT a platform-wide topic growth estimate.
        combined_velocity = sum(
            video["views_per_hour"]
            for video in topic_videos
        )

        results.append({
            "topic": topic,
            "video_count": len(topic_videos),
            "creator_count": len(channels),
            "combined_views_per_hour": combined_velocity,
            "videos": topic_videos,
        })

    results.sort(
        key=lambda item: item["combined_views_per_hour"],
        reverse=True,
    )

    return results


if __name__ == "__main__":
    clusters = cluster_trending_videos()

    print("\nTRENDING TOPIC CLUSTERS\n")

    for rank, cluster in enumerate(clusters[:10], start=1):
        print(
            f"{rank}. {cluster['topic']}\n"
            f"   Videos: {cluster['video_count']}\n"
            f"   Combined views/hour: "
            f"{cluster['combined_views_per_hour']:,}\n"
        )
