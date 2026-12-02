"""Pre-publish guard against near-duplicate post bodies.

Compares each candidate body with recently published posts in BLOG_REPO and
with posts accepted earlier in the same run. A candidate whose 5-gram Jaccard
similarity reaches the threshold is held back from publishing.

Measured baseline (350 published posts, 2026-12-02): normal post pairs have a
median similarity of 0.03 (90th percentile 0.08), while template duplicates
sit at 0.7 or above. The 0.5 default lies in the empty gap between them.

History loading is fail-open: if BLOG_REPO cannot be read, posts are still
checked against each other and publishing continues with a warning.
"""

import logging
import os
from typing import Callable

from agents.recent_topic_guard import load_recent_post_files

logger = logging.getLogger(__name__)

BODY_SIMILARITY_THRESHOLD = 0.5
HISTORY_DAYS = 180
HISTORY_MAX_POSTS = 400
SHINGLE_SIZE = 5

HistoryLoader = Callable[[int], list[tuple[str, str]]]


def strip_front_matter(text: str) -> str:
    if not text.startswith("---"):
        return text
    end = text.find("\n---", 3)
    return text[end + 4:] if end > 0 else text


def _shingles(text: str) -> set[str]:
    compact = "".join(str(text or "").split())
    return {compact[i:i + SHINGLE_SIZE] for i in range(len(compact) - SHINGLE_SIZE + 1)}


def body_similarity(a: str, b: str) -> float:
    sa, sb = _shingles(a), _shingles(b)
    return len(sa & sb) / max(1, len(sa | sb))


def _default_loader(days: int) -> list[tuple[str, str]]:
    return load_recent_post_files(days=days, max_posts=HISTORY_MAX_POSTS)


def _load_history(loader: HistoryLoader, days: int) -> tuple[list[tuple[str, set[str]]], bool]:
    try:
        files = loader(days)
    except Exception as exc:  # fail-open by design; see module docstring
        logger.warning("[BODY-GUARD] history load failed; fail-open: %s", exc)
        return [], False
    if not files:  # missing GitHub config also lands here: nothing was compared
        logger.warning("[BODY-GUARD] no published history loaded; only same-run posts are compared")
        return [], False
    return [(name, _shingles(strip_front_matter(raw))) for name, raw in files], True


def _best_match(candidate: set[str], references: list[tuple[str, set[str]]]) -> tuple[float, str]:
    best_score, best_name = 0.0, ""
    for name, shingles in references:
        score = len(candidate & shingles) / max(1, len(candidate | shingles))
        if score > best_score:
            best_score, best_name = score, name
    return best_score, best_name


def apply_body_duplicate_guard(
    posts: list[dict],
    history: list[tuple[str, str]] | None = None,
    loader: HistoryLoader = _default_loader,
    threshold: float | None = None,
    days: int | None = None,
) -> tuple[list[dict], list[dict], dict]:
    """Return (kept, blocked, summary). Pass ``history`` to skip loading from GitHub."""
    threshold = threshold if threshold is not None else float(os.getenv("BODY_GUARD_THRESHOLD", BODY_SIMILARITY_THRESHOLD))
    days = days if days is not None else int(os.getenv("BODY_GUARD_DAYS", HISTORY_DAYS))
    if history is None:
        references, loaded = _load_history(loader, days)
    else:
        references, loaded = [(n, _shingles(strip_front_matter(r))) for n, r in history], True
    history_count = len(references)

    kept, blocked = [], []
    for post in (p for p in posts if not p.get("error")):
        candidate = _shingles(post.get("content", ""))
        score, matched = _best_match(candidate, references)
        post["body_guard"] = {"pass": score < threshold, "similarity": round(score, 3), "matched": matched}
        if score >= threshold:
            blocked.append(post)
            logger.warning("[BODY-GUARD] BLOCK '%s' ~ %s (%.3f)", post.get("title"), matched, score)
            continue
        kept.append(post)
        references.append((f"batch:{post.get('title', '')}", candidate))

    summary = {"threshold": threshold, "days": days, "history_loaded": loaded,
               "history_posts": history_count, "kept": len(kept), "blocked": len(blocked),
               "blocked_posts": [{"title": p.get("title"), **p["body_guard"]} for p in blocked]}
    return kept, blocked, summary
