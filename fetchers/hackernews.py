"""
HackerNews fetcher — Firebase REST API.

Fetches top story IDs, then fetches each story's details in parallel.
Returns [] on any error (per-fetcher isolation).
"""

import asyncio
import httpx

HN_TOP_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"
REQUEST_TIMEOUT = 5.0  # seconds per request


async def _fetch_story(client: httpx.AsyncClient, story_id: int) -> dict | None:
    """Fetch a single story by ID. Returns None on failure."""
    try:
        resp = await client.get(HN_ITEM_URL.format(story_id), timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        if not data or data.get("type") != "story" or not data.get("title"):
            return None
        return {
            "title": data.get("title", ""),
            "url": data.get("url", f"https://news.ycombinator.com/item?id={story_id}"),
            "source": "HackerNews",
            "source_url": f"https://news.ycombinator.com/item?id={story_id}",
            "score": data.get("score", 0),
            "comments": data.get("descendants", 0),
        }
    except Exception:
        return None


async def fetch_top(limit: int = 30) -> list[dict]:
    """Fetch top `limit` HackerNews stories by score."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(HN_TOP_URL, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            story_ids = resp.json()[:limit]

            tasks = [_fetch_story(client, sid) for sid in story_ids]
            results = await asyncio.gather(*tasks)
            return [r for r in results if r is not None]
    except Exception:
        pass
    return []
