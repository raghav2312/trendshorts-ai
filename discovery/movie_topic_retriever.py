
"""
Retrieve movie-related videos using semantic similarity.

This first version uses known movie topics as search queries.
It does not perform final topic classification.
"""

from discovery.faiss_index import (
    build_video_index,
    search_similar_videos,
)


# Temporary seed topics used to test our retrieval system.
# Later, these will come from a movie-topic registry.
MOVIE_TOPICS = {
    "avengers_doomsday": (
        "Avengers Doomsday Marvel movie Doctor Doom "
        "trailer characters and fan theories"
    ),
    "superman": (
        "Superman DC superhero movie trailers "
        "cast and film discussion"
    ),
    "avatar": (
        "Avatar James Cameron science fiction "
        "movie trailers and film discussion"
    ),
}


def retrieve_movie_candidates(top_k=5):
    """
    Retrieve similar videos for each known movie topic.

    Return candidate matches grouped by topic.
    """

    # Build our existing FAISS title index.
    index, videos, model = build_video_index()

    if index is None:
        print("No YouTube videos available.")
        return {}

    topic_matches = {}

    for topic_id, query in MOVIE_TOPICS.items():

        # Search all indexed titles for this movie topic.
        matches = search_similar_videos(
            query=query,
            index=index,
            videos=videos,
            model=model,
            top_k=top_k,
        )

        topic_matches[topic_id] = matches

    return topic_matches


if __name__ == "__main__":

    results = retrieve_movie_candidates(top_k=5)

    for topic_id, matches in results.items():

        print(f"\nTOPIC: {topic_id}")

        for match in matches:
            print(
                f"  {match['similarity']:.3f}"
                f" | {match['title']}"
            )
