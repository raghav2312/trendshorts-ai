"""
After collecting info about previously popular videos and adding a tracking id, we take another snapshot to measure growth for the same ids and append it
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from integrations.youtube_client import get_videos_by_ids


# Resolve paths relative to the project, not the terminal.
BASE_DIR = Path(__file__).resolve().parent.parent
SNAPSHOT_PATH = BASE_DIR / "data" / "snapshots" / "youtube.jsonl"


def track_existing_videos():
    """
    Refresh statistics for videos previously discovered.

    Earlier snapshots remain intact so we can compare
    observations over time.
    """

    if not SNAPSHOT_PATH.exists():
        raise FileNotFoundError(
            "No snapshots found. Run youtube_snapshot first."
        )

    # Collect unique video IDs from all prior observations.
    # A video may appear in more than one snapshot.
    video_ids = set()

    with SNAPSHOT_PATH.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                record = json.loads(line)
                video_ids.add(record["id"])

    # YouTube's videos.list endpoint accepts up to 50 IDs
    # per request, so process larger collections in batches.
    video_ids = sorted(video_ids)
    collected_at = datetime.now(timezone.utc).isoformat()
    total_saved = 0

    for start in range(0, len(video_ids), 50):
        batch = video_ids[start:start + 50]

        videos = get_videos_by_ids(batch)

        # Append each observation instead of overwriting history.
        with SNAPSHOT_PATH.open("a", encoding="utf-8") as file:
            for video in videos:
                record = {
                    "collected_at": collected_at,
                    "region": "CA",
                    **video,
                }

                file.write(json.dumps(record) + "\n")
                total_saved += 1

    print(f"Tracked {total_saved} existing videos")
    print(f"Collected at: {collected_at}")


if __name__ == "__main__":
    track_existing_videos()
