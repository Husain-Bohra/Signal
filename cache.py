"""
File-based JSON cache for digest results.

Stores {fetched_at, sources_loaded, items} in cache/digest.json.
Cache valid for CACHE_TTL_HOURS (default 2, configurable via env).
Atomic writes via temp file + rename.
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_FILE = CACHE_DIR / "digest.json"


def _ttl_hours() -> float:
    try:
        return float(os.getenv("CACHE_TTL_HOURS", "2"))
    except ValueError:
        return 2.0


def get_cached_digest() -> dict | None:
    """Return cached digest if it exists and is fresh. Otherwise None."""
    if not CACHE_FILE.exists():
        return None
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        fetched_at = datetime.fromisoformat(data["fetched_at"])
        age_hours = (datetime.now(timezone.utc) - fetched_at).total_seconds() / 3600
        if age_hours < _ttl_hours():
            return data
        return None  # stale
    except Exception:
        return None


def save_digest(items: list[dict], sources_loaded: list[str]) -> dict:
    """Write digest to cache and return the stored payload."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "sources_loaded": sources_loaded,
        "items": items,
    }
    # Atomic write: write to temp file, then rename
    fd, tmp_path = tempfile.mkstemp(dir=CACHE_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp_path, CACHE_FILE)
    except Exception:
        # Clean up temp file on failure
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return payload
