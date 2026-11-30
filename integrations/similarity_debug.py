
from itertools import combinations

from sentence_transformers import SentenceTransformer

from integrations.category_ranker import get_ranked_videos


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def inspect_similarities():
    """Print the most semantically similar video-title pairs."""

    # Include every non-music video, without truncating the list.
    videos = get_ranked_videos(exclude_music=True, limit=None)

    titles = [video["title"] for video in videos]

    # The model generates a vector for each title.
    model = SentenceTransformer(MODEL_NAME, device="cpu")

    embeddings = model.encode(
        titles,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    # Compare each distinct pair exactly once.
    pairs = []

    for i, j in combinations(range(len(videos)), 2):

        # Normalized vectors allow dot products to represent
        # cosine similarity.
        score = float(embeddings[i] @ embeddings[j])

        pairs.append((score, titles[i], titles[j]))

    pairs.sort(reverse=True)

    print("\nTOP 15 MOST SIMILAR TITLE PAIRS\n")

    for score, title_a, title_b in pairs[:15]:
        print(f"Similarity: {score:.3f}")
        print(f"  A: {title_a}")
        print(f"  B: {title_b}\n")


if __name__ == "__main__":
    inspect_similarities()
