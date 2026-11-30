"""
This is where the real growth calculation happens and we get the top 10 fastest growing videos
Its based on thre concepts
Popularity: How many total views a video has accumulated.
Velocity: How quickly its views are increasing.
Topic relevance: Whether the subject is suitable for a new, original Short.
"""
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
SNAPSHOT_PATH = BASE_DIR / "data" / "snapshots" / "youtube.jsonl"


def calculate_view_growth():
    """
    Compare the earliest and latest observations per video.

    Returns videos ranked by observed views gained per hour.
    """

    # Group all historical observations by their YouTube ID.
    # This lets us match the same video across snapshots.
    history = defaultdict(list)

    with SNAPSHOT_PATH.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)

            # Parse ISO timestamps into timezone-aware objects.
            record["timestamp"] = datetime.fromisoformat(
                record["collected_at"].replace("Z", "+00:00")
            )

            history[record["id"]].append(record)

    results = []

    for video_id, observations in history.items():

        # We cannot calculate growth from a single observation.
        if len(observations) < 2:
            continue

        # Sort by time because JSONL rows may not always
        # be stored chronologically.
        observations.sort(key=lambda x: x["timestamp"])

        first = observations[0]
        latest = observations[-1]

        # Convert the time difference into hours.
        elapsed_hours = (
            latest["timestamp"] - first["timestamp"]
        ).total_seconds() / 3600

        if elapsed_hours <= 0:
            continue

        # YouTube reports cumulative views, not daily views.
        # The difference measures observed growth.
        views_gained = latest["views"] - first["views"]

        # A decrease can result from YouTube adjustments.
        # Don't treat such an interval as positive growth.
        if views_gained < 0:
            continue

        views_per_hour = views_gained / elapsed_hours

        results.append({
            "id": video_id,
            "title": latest["title"],
            "category_id": latest.get("category_id"),
            "views_gained": views_gained,
            "elapsed_hours": round(elapsed_hours, 3),
            "views_per_hour": round(views_per_hour),
            # Use the stored URL, or construct one from the video ID.
            # This also supports synthetic test records without a URL.
            "url": latest.get("url") or (
                f"https://www.youtube.com/watch?v={video_id}"
            ),
            "channel": latest.get("channel", ""),
        })

    # Rank videos by observed growth velocity.
    results.sort(
        key=lambda item: item["views_per_hour"],
        reverse=True,
    )

    return results


if __name__ == "__main__":
    rankings = calculate_view_growth()

    print("\nTOP 10 FASTEST-GROWING VIDEOS\n")

    for rank, video in enumerate(rankings[:10], start=1):
        print(
            f"{rank}. {video['title']}\n"
            f"   Views gained: {video['views_gained']:,}\n"
            f"   Views/hour: {video['views_per_hour']:,}\n"
            f"   Category ID: {video['category_id']}\n"
        )
