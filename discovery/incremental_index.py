"""
Right now, your faiss_index.py rebuilds the entire index whenever you run it.
That means if we have 10,000 videos and discover 20 new ones, we'd unnecessarily generate embeddings for all 10,020 videos again.
We want to change that to generate embeddings of the 20 new ones
"""
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from discovery.category_ranker import get_ranked_videos


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class IncrementalVideoIndex:
    """
    Maintain a FAISS index as new videos arrive.

    Videos are identified by their YouTube IDs.
    Repeated IDs are ignored to prevent duplicate vectors.
    """

    def __init__(self):
        # Load the embedding model only once.
        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu",
        )

        # MiniLM produces 384-dimensional embeddings.
        self.dimensions = self.model.get_embedding_dimension()

        # Exact inner-product index.
        # Normalized embeddings make this cosine similarity.
        self.index = faiss.IndexFlatIP(self.dimensions)

        # FAISS row position -> video metadata.
        self.videos = []

        # Track IDs already inserted into the index.
        self.video_ids = set()

    def add_videos(self, incoming_videos):
        """
        Insert only videos whose IDs aren't indexed yet.

        Returns the number of newly inserted videos.
        """

        new_videos = []
        seen_in_batch = set()

        for video in incoming_videos:
            video_id = video["id"]

            # Skip previously indexed videos and duplicates
            # within the current incoming batch.
            if (
                video_id in self.video_ids
                or video_id in seen_in_batch
            ):
                continue

            seen_in_batch.add(video_id)
            new_videos.append(video)

        if not new_videos:
            return 0

        # Only generate embeddings for new videos.
        titles = [video["title"] for video in new_videos]

        embeddings = self.model.encode(
            titles,
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype(np.float32)

        # Append embeddings to the existing FAISS index.
        self.index.add(embeddings)

        # Keep metadata aligned with FAISS row positions.
        self.videos.extend(new_videos)

        self.video_ids.update(
            video["id"] for video in new_videos
        )

        return len(new_videos)

    def search(self, query, top_k=5):
        """Retrieve the nearest indexed videos."""

        if not self.index.ntotal or top_k <= 0:
            return []

        query_vector = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype(np.float32)

        scores, positions = self.index.search(
            query_vector,
            min(top_k, self.index.ntotal),
        )

        results = []

        for score, position in zip(scores[0], positions[0]):
            if position < 0:
                continue

            video = self.videos[int(position)]

            results.append({
                "id": video["id"],
                "title": video["title"],
                "similarity": round(float(score), 3),
            })

        return results


if __name__ == "__main__":
    # Reuse our existing five synthetic videos.
    videos = get_ranked_videos(
        exclude_music=True,
        limit=None,
    )

    store = IncrementalVideoIndex()

    # Simulate the first ingestion batch.
    first_batch = videos[:3]
    added = store.add_videos(first_batch)

    print(f"First batch added: {added}")
    print(f"Index size: {store.index.ntotal}")

    # Simulate a later ingestion batch.
    second_batch = videos[3:]
    added = store.add_videos(second_batch)

    print(f"\nSecond batch added: {added}")
    print(f"Index size: {store.index.ntotal}")

    # Simulate receiving already-known videos again.
    added = store.add_videos(videos)

    print(f"\nDuplicate batch added: {added}")
    print(f"Final index size: {store.index.ntotal}")

    print("\nSIMILARITY SEARCH\n")

    matches = store.search(
        "Doctor Doom Avengers movie",
        top_k=3,
    )

    for match in matches:
        print(
            f"{match['similarity']:.3f} | "
            f"{match['title']}"
        )
