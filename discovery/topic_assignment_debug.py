
"""
Compare how strongly each indexed video matches our movie topics.

Diagnostic only: this does not assign final topic labels.
"""

from discovery.movie_topic_retriever import MOVIE_TOPICS
from discovery.faiss_index import build_video_index


def main():

    index, videos, model = build_video_index()

    if index is None:
        print("No videos indexed.")
        return

    # Embed the topic descriptions using the same model
    # that generated our existing video embeddings.
    topic_ids = list(MOVIE_TOPICS)

    topic_embeddings = model.encode(
        [MOVIE_TOPICS[topic_id] for topic_id in topic_ids],
        normalize_embeddings=True,
    )

    # Encode every video title.
    video_embeddings = model.encode(
        [video["title"] for video in videos],
        normalize_embeddings=True,
    )

    # Matrix multiplication calculates cosine similarity
    # because both sets of vectors are normalized.
    scores = video_embeddings @ topic_embeddings.T

    for video, video_scores in zip(videos, scores):

        # Rank topic scores from highest to lowest.
        ranked = sorted(
            zip(topic_ids, video_scores),
            key=lambda item: float(item[1]),
            reverse=True,
        )

        best_topic, best_score = ranked[0]
        second_topic, second_score = ranked[1]

        # Difference between the best and second-best topics.
        margin = float(best_score - second_score)

        print(f"\nVIDEO: {video['title']}")
        print(f"Best topic: {best_topic} ({best_score:.3f})")
        print(f"Second: {second_topic} ({second_score:.3f})")
        print(f"Margin: {margin:.3f}")


if __name__ == "__main__":
    main()
