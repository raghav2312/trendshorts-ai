
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from discovery.category_ranker import get_ranked_videos


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def build_video_index():
    """
    Build a FAISS index from YouTube video-title embeddings.

    Returns the index and videos in matching row order.
    """

    # Retrieve all non-music videos from our existing pipeline.
    videos = get_ranked_videos(
        exclude_music=True,
        limit=None,
    )

    # Always return three values, even when there are no videos.
    if not videos:
        return None, [], None

    titles = [video["title"] for video in videos]

    # Load our local sentence embedding model.
    model = SentenceTransformer(MODEL_NAME, device="cpu")

    # Normalize vectors so inner product equals cosine similarity.
    embeddings = model.encode(
        titles,
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype(np.float32)

    dimensions = embeddings.shape[1]

    # IndexFlatIP performs exact inner-product search.
    # With normalized vectors, this is cosine similarity.
    index = faiss.IndexFlatIP(dimensions)

    # Store all embeddings inside the FAISS index.
    index.add(embeddings)

    print(f"Indexed {index.ntotal} videos")
    print(f"Embedding dimensions: {dimensions}")

    return index, videos, model


def search_similar_videos(query, index, videos, model, top_k=5):
    """Find videos whose titles are semantically close to a query."""

    # Encode the query using the same model and normalization.
    query_embedding = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype(np.float32)

    # Search for the closest matching video embeddings.
    scores, indices = index.search(
        query_embedding,
        min(top_k, index.ntotal),
    )

    results = []


    """
    This loop turns FAISSâ€™s search results into a list of matching videos.
    For each match, FAISS gives you two things: a similarity score and the row position of the matching titleâ€™s embedding.
    """
    for score, position in zip(scores[0], indices[0]):
        if position < 0:
            continue

        results.append({
            "title": videos[position]["title"],
            "similarity": round(float(score), 3),
            "video_id": videos[position]["id"],
        })

    return results


if __name__ == "__main__":
    index, videos, model = build_video_index()

    if index is None:
        print("No videos available to index.")
    else:
        query = "Doctor Doom and Avengers Doomsday trailer"

        print(f"\nQuery: {query}\n")

        for result in search_similar_videos(
            query, index, videos, model
        ):
            print(
                f"Similarity: {result['similarity']:.3f}"
                f" | {result['title']}"
            )
