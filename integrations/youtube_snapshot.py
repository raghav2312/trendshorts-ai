"""
Snapshoting growth in views for current top 25 popular videos in Canada.
One limitation: repeatedly fetching mostPopular won't guarantee the same videos appear in every snapshot. We'll later track previously discovered video IDs explicitly, so growth calculations use matching videos.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from integrations.youtube_client import get_popular_videos


# Keep observations separate from our sample benchmark data.
# Each line will represent one video at one observation time.
BASE_DIR = Path(__file__).resolve().parent.parent
SNAPSHOT_PATH = BASE_DIR / "data" / "snapshots" / "youtube.jsonl"


def save_snapshot():
    """Fetch popular Canadian videos and store observations."""

    # Make a single timestamp for the entire batch.
    # UTC allows us to compare observations across time zones.
    collected_at = datetime.now(timezone.utc).isoformat()

    # Fetch current cumulative statistics from YouTube.
    videos = get_popular_videos(
        region="CA",
        max_results=25,
    )

    # Create the destination folder if it doesn't exist.
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Append rather than overwrite so earlier observations
    # remain available for calculating growth.
    with SNAPSHOT_PATH.open("a", encoding="utf-8") as file:
        for video in videos:
            record = {
                "collected_at": collected_at,
                "region": "CA",
                **video,
            }

            file.write(json.dumps(record) + "\n")

    print(f"Saved {len(videos)} observations")
    print(f"Collected at: {collected_at}")
    print(f"File: {SNAPSHOT_PATH}")


if __name__ == "__main__":
    save_snapshot()
