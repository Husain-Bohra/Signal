"""
YouTube fetcher — Data API v3 (trending/most popular).

Returns [] immediately if YOUTUBE_API_KEY is not set.
Score = viewCount // 1000 to bring into comparable magnitude range.
"""

import os
import httpx

YOUTUBE_API_URL = "https://www.googleapis.com/youtube/v3/videos"
REQUEST_TIMEOUT = 5.0


async def fetch_top(limit: int = 10) -> list[dict]:
    """Fetch trending YouTube videos for the configured region."""
    api_key = os.getenv("YOUTUBE_API_KEY", "")
    if not api_key:
        return []

    region = os.getenv("YOUTUBE_REGION", "IN")
    params = {
        "part": "snippet,statistics",
        "chart": "mostPopular",
        "regionCode": region,
        "maxResults": limit,
        "key": api_key,
    }
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                YOUTUBE_API_URL, params=params, timeout=REQUEST_TIMEOUT
            )
            resp.raise_for_status()
            data = resp.json()

        items = []
        for video in data.get("items", []):
            snippet = video.get("snippet", {})
            stats = video.get("statistics", {})
            video_id = video.get("id", "")
            view_count = int(stats.get("viewCount", 0))
            items.append({
                "title": snippet.get("title", ""),
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "source": "YouTube",
                "source_url": f"https://www.youtube.com/watch?v={video_id}",
                "score": view_count // 1000,
                "comments": int(stats.get("commentCount", 0)),
            })
        return items
    except Exception:
        return []
