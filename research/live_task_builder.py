"""
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from discovery.faiss_index import (
    build_video_index,
    search_similar_videos,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "live_tasks" / "research_task.json"
)


def build_live_task(
    topic: str,
    similarity_threshold: float = 0.50,
) -> dict:
    """
    Build an LLM research task from actual YouTube observations.

    FAISS retrieves related titles, but does not verify
    the truth of any claims made in those titles.
    """

    # Build the index from our cleaned YouTube snapshots.
    index, videos, model = build_video_index()

    if index is None:
        raise ValueError("No videos available for retrieval.")

    # Retrieve related videos using our semantic search.
    matches = search_similar_videos(
        query=topic,
        index=index,
        videos=videos,
        model=model,
        top_k=10,
    )

    # Keep only matches above the experimental threshold.
    matches = [
        match for match in matches
        if match["similarity"] >= similarity_threshold
    ]

    if not matches:
        raise ValueError("No sufficiently similar videos found.")

    # Restore the full metadata using the original video IDs.
    videos_by_id = {
        video["id"]: video for video in videos
    }

    evidence = []

    for match in matches:
        video = videos_by_id[match["video_id"]]

        evidence.append({
            "id": video["id"],
            "title": video["title"],
            "channel": video.get("channel", "Unknown"),
            "url": video.get("url"),
            "views_per_hour": video["views_per_hour"],
            "similarity": match["similarity"],

            # These videos have not undergone independent
            # source verification.
            "verified_official_source": False,
        })

    # Create a structured task compatible with our harness.
    task = {
        "task_id": "live-trend-research",
        "task_type": "trend_research",
        "topic": topic,
        "target_platform": "youtube_shorts",
        "target_duration_seconds": 45,
        "audience": "Entertainment and gaming viewers",
        "input_data": {
            "source_type": "live_youtube_api",
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "observed_video_count": len(evidence),
            "videos": evidence,
            "growth_data_warning": (
                "View growth is extrapolated from a very short "
                "observation interval and may be unreliable."
            ),
        },
        "instructions": [
            "Propose one original YouTube Short concept.",
            "Use only the supplied evidence.",
            "Treat video titles as unverified claims.",
            "Do not invent announcements or plot details.",
            "Distinguish fan theories from confirmed news.",
            "Mark unsupported claims for external verification.",
            "Return structured JSON matching the research schema.",
        ],
    }

    return task


if __name__ == "__main__":
    task = build_live_task(
        topic="Doctor Doom and Avengers Doomsday trailer"
    )

    # Keep generated live tasks separate from fixed benchmarks.
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_PATH.write_text(
        json.dumps(task, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nLIVE RESEARCH TASK CREATED\n")
    print(f"Topic: {task['topic']}")
    print(
        f"Evidence videos: "
        f"{task['input_data']['observed_video_count']}"
    )
    print(f"Saved to: {OUTPUT_PATH}")

    for video in task["input_data"]["videos"]:
        print(
            f" - {video['title']} "
            f"(similarity: {video['similarity']})"
        )
