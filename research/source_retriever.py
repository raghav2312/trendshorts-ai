"""
Retrievng external evidence
"""
from typing import Protocol


class SourceRetriever(Protocol):
    """
    Common interface for retrieving external evidence.

    Later implementations may use a search API,
    official websites, or another retrieval service.
    """

    def search(self, claim: str) -> list[dict]:
        """
        Retrieve sources relevant to a claim.

        Each result should eventually contain:
        - source_id
        - url
        - title
        - excerpt
        - retrieved_by
        """
        ...


class MockSourceRetriever:
    """
    Offline retriever for testing the verification pipeline.

    Returns predefined evidence, without using an API.
    """

    def __init__(self, sources: dict[str, list[dict]]):
        self.sources = sources

    def search(self, claim: str) -> list[dict]:
        return self.sources.get(claim, [])




import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from tavily import TavilyClient


class TavilySourceRetriever:
    """
    Retrieve web evidence for a research claim.

    This class searches the web and returns source metadata
    and extracted text. It does NOT verify the claim.
    """

    def __init__(self):
        # Load the API key from the project's .env file.
        load_dotenv()

        api_key = os.getenv("TAVILY_API_KEY")

        if not api_key:
            raise ValueError("TAVILY_API_KEY is missing.")

        self.client = TavilyClient(api_key=api_key)

    def search(self, claim: str) -> list[dict]:
        """Search for sources relevant to one claim."""

        if not claim.strip():
            raise ValueError("Cannot search an empty claim.")

        # Request extracted page text along with search results.
        response = self.client.search(
            query=claim,
            search_depth="basic",
            max_results=3,
            include_raw_content="text",
            include_answer=False,
        )

        retrieved_at = datetime.now(timezone.utc).isoformat()

        sources = []

        for result in response.get("results", []):
            url = result.get("url")
            raw_content = result.get("raw_content")

            # Ignore results without a URL or extracted page text.
            if not url or not raw_content:
                continue

            sources.append(
                {
                    "source_id": f"source-{len(sources) + 1:03d}",
                    "url": url,
                    "title": result.get("title", ""),
                    "excerpt": raw_content[:3000],
                    "retrieved_by": "tavily",
                    "retrieved_at": retrieved_at,
                    "published_date": result.get("published_date"),
                }
            )

        return sources
