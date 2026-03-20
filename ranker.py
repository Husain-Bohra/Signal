"""
Ranking engine for Signal.

Per-source min-max normalisation to 0–100 scale with:
  - Low-volume fix: skip normalisation if source has < MIN_ITEMS_FOR_NORM items
  - Comment blending: final_score = SCORE_WEIGHT * norm_score + COMMENT_WEIGHT * norm_comments
"""

from collections import defaultdict
from typing import Any

# ── Config ────────────────────────────────────────────────────────────────
DEFAULT_TOP_N = 30         # number of items in the final digest
SCORE_WEIGHT = 0.7         # weight for normalised engagement score
COMMENT_WEIGHT = 0.3       # weight for normalised comment count
MIN_ITEMS_FOR_NORM = 5     # minimum items per source for full normalisation
# ──────────────────────────────────────────────────────────────────────────


def _min_max(value: float, min_val: float, max_val: float) -> float:
    """Normalise a value to 0–100 given min and max."""
    if max_val == min_val:
        return 50.0  # all items equal → midpoint
    return ((value - min_val) / (max_val - min_val)) * 100.0


def normalize_and_rank(items: list[dict[str, Any]], top_n: int = DEFAULT_TOP_N) -> list[dict[str, Any]]:
    """
    Normalise scores per-source, blend with comment signal, sort, and trim.

    Each item is expected to have: title, url, source, source_url, score, comments.
    Adds: normalized_score (float 0–100), rank (int 1-based).
    """
    if not items:
        return []

    # Group by source
    by_source: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        by_source[item["source"]].append(item)

    normalised: list[dict[str, Any]] = []

    for source, group in by_source.items():
        scores = [it["score"] for it in group]
        comments = [it["comments"] for it in group]

        s_min, s_max = min(scores), max(scores)
        c_min, c_max = min(comments), max(comments)

        use_full_norm = len(group) >= MIN_ITEMS_FOR_NORM

        for item in group:
            if use_full_norm:
                ns = _min_max(item["score"], s_min, s_max)
                nc = _min_max(item["comments"], c_min, c_max)
            else:
                # Proportional scoring: scale relative to the max in source,
                # but cap at 75 to avoid inflating tiny samples to top rank.
                ns = (item["score"] / s_max * 75.0) if s_max > 0 else 25.0
                nc = (item["comments"] / c_max * 75.0) if c_max > 0 else 25.0

            blended = SCORE_WEIGHT * ns + COMMENT_WEIGHT * nc

            normalised.append({**item, "normalized_score": int(blended * 100) / 100.0})

    # Sort descending by blended normalised score
    normalised.sort(key=lambda x: x["normalized_score"], reverse=True)

    # Trim and assign ranks
    top: list[dict[str, Any]] = list(normalised[:top_n])  # type: ignore[index]
    for i, item in enumerate(top, 1):
        item["rank"] = i

    return top
