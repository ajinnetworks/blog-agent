"""Regression: block posts whose body nearly duplicates a published or same-run post.

Measured on 350 published posts (2026-12-02): 47 posts in two clusters had
near-identical bodies (5-gram Jaccard >= 0.7) because the old deterministic
template ignored the topic. Normal post pairs sit below 0.1, so the 0.5
threshold lies in the empty gap between the two groups.
"""

from agents.body_duplicate_guard import (
    BODY_SIMILARITY_THRESHOLD,
    apply_body_duplicate_guard,
    body_similarity,
    strip_front_matter,
)
from agents.content_enricher import _technical_body, enrich_post
from agents.safe_content_engine_v2 import CATEGORY_ORDER, CATEGORY_SUBJECTS

# Old (V1-style) template bodies: different topics, near-identical text.
V1_BODY_A = _technical_body("AMR 교차로 교통제어 도입 전 검토", "물류자동화")
V1_BODY_B = _technical_body("자동창고 입출고 병목 개선 방법", "물류자동화")


def _post(title: str, content: str) -> dict:
    return {"title": title, "content": content}


def _safe_mode_body(category: str, subject: str) -> str:
    keyword = f"{subject} 설계 시 사전 검증 기준"
    return enrich_post({"title": keyword, "category": category, "content": "짧은 초안",
                        "source_topic": {"keyword": keyword, "category": category}})["content"]


def it_should_strip_jekyll_front_matter() -> None:
    raw = "---\ntitle: x\ntags: [a]\n---\n# 본문\n내용"
    assert strip_front_matter(raw) == "\n# 본문\n내용", repr(strip_front_matter(raw))
    assert strip_front_matter("# 머리말 없음") == "# 머리말 없음"


def it_should_block_a_post_duplicating_published_history() -> None:
    assert body_similarity(V1_BODY_A, V1_BODY_B) >= BODY_SIMILARITY_THRESHOLD
    kept, blocked, summary = apply_body_duplicate_guard(
        [_post("새 글", V1_BODY_B)], history=[("2026-09-01-old.md", V1_BODY_A)])
    assert not kept and len(blocked) == 1, summary
    guard = blocked[0]["body_guard"]
    assert guard["pass"] is False and guard["matched"] == "2026-09-01-old.md", guard
    assert summary["blocked"] == 1 and summary["history_loaded"] is True, summary


def it_should_block_the_later_of_two_duplicates_in_one_run() -> None:
    posts = [_post("첫 글", V1_BODY_A), _post("둘째 글", V1_BODY_B)]
    kept, blocked, _ = apply_body_duplicate_guard(posts, history=[])
    assert [p["title"] for p in kept] == ["첫 글"], kept
    assert blocked[0]["body_guard"]["matched"] == "batch:첫 글", blocked


def it_should_pass_every_safe_mode_body_against_template_history() -> None:
    history = [("v1-a.md", V1_BODY_A), ("v1-b.md", V1_BODY_B)]
    posts = [_post(s, _safe_mode_body(c, s)) for c in CATEGORY_ORDER for s in CATEGORY_SUBJECTS[c]]
    for post in posts:
        kept, blocked, _ = apply_body_duplicate_guard([post], history=history)
        assert kept and not blocked, (post["title"], post.get("body_guard"))


def it_should_keep_all_distinct_safe_mode_subjects_in_one_run() -> None:
    # Shared Safe Mode scaffolding alone scores 0.3-0.56 between subjects; it must
    # not count toward duplication (found in review: 144 of 180 were blocked).
    posts = [_post(s, _safe_mode_body(c, s)) for c in CATEGORY_ORDER for s in CATEGORY_SUBJECTS[c]]
    kept, blocked, summary = apply_body_duplicate_guard(posts, history=[])
    assert len(kept) == len(posts) and not blocked, summary["blocked_posts"][:3]


def it_should_block_republishing_the_same_safe_mode_subject() -> None:
    subject = CATEGORY_SUBJECTS["물류자동화"][0]
    published = ("2026-12-01-same.md", _safe_mode_body("물류자동화", subject))
    kept, blocked, _ = apply_body_duplicate_guard(
        [_post("재게시", _safe_mode_body("물류자동화", subject))], history=[published])
    assert not kept and blocked[0]["body_guard"]["matched"] == "2026-12-01-same.md", blocked


def it_should_fail_open_when_history_cannot_load() -> None:
    def broken_loader(days: int):
        raise RuntimeError("GitHub unavailable")

    kept, blocked, summary = apply_body_duplicate_guard(
        [_post("새 글", V1_BODY_A)], loader=broken_loader)
    assert len(kept) == 1 and not blocked, summary
    assert summary["history_loaded"] is False and summary["history_posts"] == 0, summary


def it_should_report_empty_history_as_not_loaded() -> None:
    kept, _, summary = apply_body_duplicate_guard([_post("새 글", V1_BODY_A)], loader=lambda days: [])
    assert len(kept) == 1 and summary["history_loaded"] is False, summary


def it_should_skip_posts_already_marked_as_errors() -> None:
    posts = [{"title": "실패", "error": "writer failed"}, _post("정상", V1_BODY_A)]
    kept, blocked, _ = apply_body_duplicate_guard(posts, history=[])
    assert [p["title"] for p in kept] == ["정상"] and not blocked, kept


def main() -> None:
    it_should_strip_jekyll_front_matter()
    it_should_block_a_post_duplicating_published_history()
    it_should_block_the_later_of_two_duplicates_in_one_run()
    it_should_pass_every_safe_mode_body_against_template_history()
    it_should_keep_all_distinct_safe_mode_subjects_in_one_run()
    it_should_block_republishing_the_same_safe_mode_subject()
    it_should_fail_open_when_history_cannot_load()
    it_should_report_empty_history_as_not_loaded()
    it_should_skip_posts_already_marked_as_errors()
    print("BODY DUPLICATE GUARD TESTS: PASS")
    print(f"threshold={BODY_SIMILARITY_THRESHOLD}")


if __name__ == "__main__":
    main()
