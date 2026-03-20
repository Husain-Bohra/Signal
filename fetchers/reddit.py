"""
Reddit fetcher — public JSON API.

Fetches top-of-day posts from a configurable list of subreddits.
Each subreddit fails independently; partial results are returned.
"""

import asyncio
import httpx

# ── Config ────────────────────────────────────────────────────────────────
# Edit this list to change which subreddits are included in the digest.
DEFAULT_SUBREDDITS: list[str] = [
    "technology",
    "artificial",
    "MachineLearning",
    "programming",
    "science",
    "geopolitics",
    "economics",
    "cscareerquestions",
]

LIMIT_PER_SUB = 5  # max posts fetched per subreddit
REQUEST_TIMEOUT = 5.0
USER_AGENT = "Signal-Digest/1.0 (personal project; async fetch)"
# ──────────────────────────────────────────────────────────────────────────


async def _fetch_subreddit(
    client: httpx.AsyncClient, subreddit: str, limit: int
) -> list[dict]:
    """Fetch top-of-day posts from a single subreddit. Returns [] on failure."""
    url = f"https://www.reddit.com/r/{subreddit}/top.json"
    params = {"t": "day", "limit": limit}
    headers = {"User-Agent": USER_AGENT}
    try:
        resp = await client.get(
            url, params=params, headers=headers, timeout=REQUEST_TIMEOUT,
            follow_redirects=True,
        )
        resp.raise_for_status()
        posts = resp.json().get("data", {}).get("children", [])
        items = []
        for post in posts:
            d = post.get("data", {})
            if not d.get("title"):
                continue
            items.append({
                "title": d.get("title", ""),
                "url": d.get("url", ""),
                "source": f"r/{subreddit}",
                "source_url": f"https://reddit.com{d.get('permalink', '')}",
                "score": d.get("ups", 0),
                "comments": d.get("num_comments", 0),
            })
        return items
    except Exception:
        return []


async def fetch_top(
    subreddits: list[str] | None = None,
    limit_per_sub: int = LIMIT_PER_SUB,
) -> list[dict]:
    """Fetch top posts from all configured subreddits concurrently."""
    subs = subreddits or DEFAULT_SUBREDDITS
    try:
        async with httpx.AsyncClient() as client:
            tasks = [_fetch_subreddit(client, sub, limit_per_sub) for sub in subs]
            results = await asyncio.gather(*tasks)
            # Flatten
            return [item for sublist in results if isinstance(sublist, list) for item in sublist]
    except Exception:
        pass
    return []
