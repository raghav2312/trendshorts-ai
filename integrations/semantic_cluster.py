"""
Adding transformer based sentence embeddings for automatic topic clustering
"""
import numpy as np
from sentence_transformers import SentenceTransformer

from integrations.category_ranker import get_ranked_videos


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Experimental threshold, not a validated optimal value.
SIMILARITY_THRESHOLD = 0.65


def discover_topics(threshold=SIMILARITY_THRESHOLD):
    """
    Group videos by semantic similarity of their titles.

    Each video joins an existing cluster only if it is
    sufficiently similar to EVERY member of that cluster.
    """

    if not -1 <= threshold <= 1:
        raise ValueError("Similarity threshold must be between -1 and 1")

    # Retrieve all ranked, non-music videos.
    videos = get_ranked_videos(
        exclude_music=True,
        limit=None,
    )

    if not videos:
        return []

    titles = [video["title"] for video in videos]

    # Download the model on first use, then load from cache.
    # Force CPU so this also works without a dedicated GPU.
    model = SentenceTransformer(MODEL_NAME, device="cpu")

    # Each title becomes a 384-dimensional vector.
    # Normalize vectors so their dot product equals cosine
    # similarity. No API call is required for encoding.
    embeddings = model.encode(
        titles,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    # Calculate similarity for every pair of titles.
    similarity_matrix = embeddings @ embeddings.T

    clusters = []

    for index, video in enumerate(videos):
        matched = False

        for cluster in clusters:
            # Complete-link condition: the new video must
            # match every existing member of the cluster.
            # This avoids chaining loosely related titles.
            if all(
                similarity_matrix[index, member] >= threshold
                for member in cluster
            ):
                cluster.append(index)
                matched = True
                break

        # Unmatched videos form their own clusters.
        if not matched:
            clusters.append([index])

    results = []

    for cluster in clusters:
        members = [videos[index] for index in cluster]

        results.append({
            # The first title is a temporary cluster label.
            # We'll generate concise topic names later.
            "topic": members[0]["title"],
            "video_count": len(members),
            "creator_count": len({
                video.get("channel", "")
                for video in members
                if video.get("channel")
            }),
            "combined_views_per_hour": sum(
                video["views_per_hour"] for video in members
            ),
            "videos": members,
        })

    results.sort(
        key=lambda item: item["combined_views_per_hour"],
        reverse=True,
    )

    return results


if __name__ == "__main__":
    clusters = discover_topics()

    print("\nSEMANTIC TOPIC CLUSTERS\n")

    for rank, cluster in enumerate(clusters, start=1):
        if cluster["video_count"] < 2:
            continue

        print(
            f"\n{rank}. {cluster['topic']}"
            f"\n   Videos: {cluster['video_count']}"
            f"\n   Creators: {cluster['creator_count']}"
        )

        for video in cluster["videos"]:
            print(f"   - {video['title']}")
