import os
import json
import logging

import requests

import app.config  # noqa: F401
from langchain.tools import tool

logger = logging.getLogger(__name__)

SEARXNG_URL = os.getenv(
    "SEARXNG_URL",
    "http://localhost:8080"
)


@tool
def search(search_query: str) -> str:
    """Search the internet for current and relevant information."""

    logger.info("Searching for: %s", search_query)

    try:
        response = requests.get(
            f"{SEARXNG_URL}/search",
            params={
                "q": search_query,
                "format": "json",
                "language": "en",
                "safesearch": 1
            },
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        results = data.get("results", [])

        if not results:
            return "No relevant search results found."

        search_results = []

        for item in results[:5]:
            search_results.append({
                "title": item.get("title"),
                "url": item.get("url"),
                "content": item.get("content"),
                "score": item.get("score")
            })

        return json.dumps(
            search_results,
            indent=2,
            ensure_ascii=False
        )

    except requests.RequestException as e:
        return f"Search service error: {str(e)}"

    except ValueError:
        return "Unable to parse search results."
