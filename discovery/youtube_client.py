"""
the code here fetches popular videos for a specific region and tracks the views/growth of the previously popular videos by tracking their ids
"""


import os

import httpx
from dotenv import load_dotenv


# Load credentials from the local .env file.
# This keeps the API key out of our Python source code.
load_dotenv()

YOUTUBE_API_URL = "https://www.googleapis.com/youtube/v3/videos"


def get_popular_videos(region="CA", max_results=10):
    """
    Fetch popular YouTube videos for a specified region.

    region: ISO country code, e.g. CA for Canada.
    max_results: Maximum number of videos to retrieve.
    """

    api_key = os.getenv("YOUTUBE_API_KEY")

    # Stop immediately if the API key hasn't been configured.
    if not api_key:
        raise ValueError(
            "Missing YOUTUBE_API_KEY in the environment."
        )

    # These parameters tell YouTube what data we want.
    params = {
        "part": "snippet,statistics",
        "chart": "mostPopular",
        "regionCode": region,
        "maxResults": max_results,
    }

    # Pass the API key in a request header rather than
    # printing it or placing it inside the request URL.
    headers = {"X-goog-api-key": api_key}

    # Timeout prevents the application from hanging indefinitely.
    with httpx.Client(timeout=15.0) as client:
        response = client.get(
            YOUTUBE_API_URL,
            params=params,
            headers=headers,
        )

        # Raise an exception for API errors such as 403 or 429.
        response.raise_for_status()

        data = response.json()

    videos = []

    for item in data.get("items", []):
        snippet = item.get("snippet", {})
        statistics = item.get("statistics", {})

        # Statistics are returned as strings by YouTube.
        # Some statistics may be absent for certain videos.
        videos.append({
            "id": item["id"],
            "title": snippet.get("title", ""),
            "channel": snippet.get("channelTitle", ""),
            "published_at": snippet.get("publishedAt"),
            "views": int(statistics.get("viewCount", 0)),
            "likes": (
                int(statistics["likeCount"])
                if "likeCount" in statistics else None
            ),
            "comments": (
                int(statistics["commentCount"])
                if "commentCount" in statistics else None
            ),
            "url": f"https://www.youtube.com/watch?v={item['id']}",
        })

    return videos




def get_videos_by_ids(video_ids):
    """
    Retrieve the latest statistics for specific YouTube videos.

    This lets us follow previously discovered videos even
    after they disappear from the mostPopular chart.

    YouTube allows up to 50 video IDs per videos.list request.
    """

    api_key = os.getenv("YOUTUBE_API_KEY")

    if not api_key:
        raise ValueError("Missing YOUTUBE_API_KEY")

    # Remove duplicate IDs while preserving their order.
    unique_ids = list(dict.fromkeys(video_ids))

    if not unique_ids:
        return []

    if len(unique_ids) > 50:
        raise ValueError("Maximum 50 video IDs per request")

    params = {
        "part": "snippet,statistics",
        "id": ",".join(unique_ids),
    }

    # Never log the API key or authentication headers.
    headers = {"X-goog-api-key": api_key}

    with httpx.Client(timeout=15.0) as client:
        response = client.get(
            YOUTUBE_API_URL,
            params=params,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()

    videos = []

    for item in data.get("items", []):
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})

        videos.append({
            "id": item["id"],
            "title": snippet.get("title", ""),
            "channel": snippet.get("channelTitle", ""),
            "published_at": snippet.get("publishedAt"),
            "category_id": snippet.get("categoryId"),       #gives an idea about which category/genre it belongs to
            "views": int(stats.get("viewCount", 0)),
            "likes": (
                int(stats["likeCount"])
                if "likeCount" in stats else None
            ),
            "comments": (
                int(stats["commentCount"])
                if "commentCount" in stats else None
            ),
            "url": (
                f"https://www.youtube.com/watch?v={item['id']}"
            ),
        })

    return videos



if __name__ == "__main__":
    # Fetch just five videos to keep our first test small.
    # Never print the API key or the request headers.
    for video in get_popular_videos(max_results=5):
        print(
            f"{video['title']}\n"
            f"Views: {video['views']:,}\n"
            f"Published: {video['published_at']}\n"
            f"URL: {video['url']}\n"
        )
