"""
Signal — Personal Daily Digest

FastAPI app serving the magazine-style digest frontend and the /api/digest endpoint.
"""

import asyncio
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from fetchers import hackernews, reddit, youtube
from ranker import normalize_and_rank
from cache import get_cached_digest, save_digest

load_dotenv()

app = FastAPI(title="Signal", docs_url=None, redoc_url=None)

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

FETCH_TIMEOUT = 10  # seconds — hard ceiling for all fetchers combined


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/digest")
async def digest(force_refresh: bool = Query(False)):
    """
    Return the ranked daily digest. Serves cached results if fresh,
    otherwise fetches from all sources concurrently.
    """
    # Check cache first
    if not force_refresh:
        cached = get_cached_digest()
        if cached:
            return JSONResponse(content=cached)

    # Fetch from all sources concurrently with a hard timeout
    hn_items: list[dict] = []
    reddit_items: list[dict] = []
    yt_items: list[dict] = []
    sources_loaded: list[str] = []

    try:
        results = await asyncio.wait_for(
            asyncio.gather(
                hackernews.fetch_top(limit=30),
                reddit.fetch_top(),
                youtube.fetch_top(limit=10),
                return_exceptions=True,
            ),
            timeout=FETCH_TIMEOUT,
        )

        r0 = results[0]
        if isinstance(r0, list):
            hn_items.extend(r0)
            if hn_items:
                sources_loaded.append("HackerNews")

        r1 = results[1]
        if isinstance(r1, list):
            reddit_items.extend(r1)
            if reddit_items:
                sources_loaded.append("Reddit")

        r2 = results[2]
        if isinstance(r2, list):
            yt_items.extend(r2)
            if yt_items:
                sources_loaded.append("YouTube")
    except asyncio.TimeoutError:
        # Partial results from whatever completed before timeout
        pass

    all_items = hn_items + reddit_items + yt_items

    if not all_items:
        return JSONResponse(
            content={
                "fetched_at": None,
                "sources_loaded": [],
                "items": [],
                "error": "All sources failed or timed out.",
            },
            status_code=502,
        )

    ranked = normalize_and_rank(all_items)
    payload = save_digest(ranked, sources_loaded)
    return JSONResponse(content=payload)
