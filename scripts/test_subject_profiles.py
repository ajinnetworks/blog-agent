"""Regression: Safe Mode bodies must differ materially between subjects.

Before subject profiles, two Safe Mode posts in the same category shared about
98% of their body (5-gram Jaccard 0.98). Each subject now carries its own
variables, failure modes, checks and RFQ inputs.
"""

import itertools
import re

from agents.content_enricher import enrich_post
from agents.content_quality import (
    MIN_DETERMINISTIC_CHARS,
    UNSUPPORTED_NUMBER_PATTERNS,
    evaluate_content_quality,
)
from agents.safe_content_engine_v2 import CATEGORY_ORDER, CATEGORY_SUBJECTS
from agents.subject_profiles import SUBJECT_PROFILES

MAX_SAME_CATEGORY_SIMILARITY = 0.60
SHINGLE_SIZE = 5
REQUIRED_KEYS = {"summary": str, "variables": list, "failure_modes": list, "checks": list, "rfq_items": list}
MIN_ITEMS = {"variables": 3, "failure_modes": 3, "checks": 3, "rfq_items": 1}


def _shingles(text: str) -> set[str]:
    compact = "".join(text.split())
    return {compact[i:i + SHINGLE_SIZE] for i in range(len(compact) - SHINGLE_SIZE + 1)}


def body_similarity(a: str, b: str) -> float:
    sa, sb = _shingles(a), _shingles(b)
    return len(sa & sb) / max(1, len(sa | sb))


def _enrich(category: str, subject: str) -> dict:
    keyword = f"{subject} 설계 시 사전 검증 기준"
    return enrich_post({
        "title": keyword,
        "category": category,
        "content": "짧은 초안",
        "source_topic": {"keyword": keyword, "category": category},
        "review_result": {"total_score": 85},
    })


def it_should_have_a_complete_profile_for_every_subject() -> None:
    subjects = {s for c in CATEGORY_ORDER for s in CATEGORY_SUBJECTS[c]}
    assert subjects == set(SUBJECT_PROFILES), subjects ^ set(SUBJECT_PROFILES)
    for subject, profile in SUBJECT_PROFILES.items():
        for key, kind in REQUIRED_KEYS.items():
            assert isinstance(profile.get(key), kind) and profile[key], (subject, key)
        for key, minimum in MIN_ITEMS.items():
            assert len(profile[key]) >= minimum, (subject, key, len(profile[key]))


def it_should_not_put_unsupported_numbers_in_profiles() -> None:
    for subject, profile in SUBJECT_PROFILES.items():
        text = " ".join([profile["summary"], *sum((profile[k] for k in MIN_ITEMS), [])])
        for pattern in UNSUPPORTED_NUMBER_PATTERNS:
            assert not pattern.findall(text), (subject, pattern.pattern)


def it_should_build_subject_bodies_that_pass_the_final_gate() -> None:
    for category in CATEGORY_ORDER:
        for subject in CATEGORY_SUBJECTS[category]:
            post = _enrich(category, subject)
            assert post["content_subject"] == subject, (subject, post.get("content_subject"))
            assert SUBJECT_PROFILES[subject]["summary"] in post["content"], subject
            result = evaluate_content_quality(post)
            length_issues = [i for i in result["issues"] if "본문 길이" in i or "기술" in i]
            assert not length_issues, (subject, length_issues)
            assert post["word_count"] >= MIN_DETERMINISTIC_CHARS, (subject, post["word_count"])
            assert not re.search(r"기준는|방법는", post["content"]), subject


def it_should_keep_same_category_bodies_distinct() -> None:
    worst = {}
    for category in CATEGORY_ORDER:
        bodies = {s: _enrich(category, s)["content"] for s in CATEGORY_SUBJECTS[category]}
        score, a, b = max((body_similarity(bodies[a], bodies[b]), a, b)
                          for a, b in itertools.combinations(bodies, 2))
        worst[category] = round(score, 2)
        assert score <= MAX_SAME_CATEGORY_SIMILARITY, (category, round(score, 3), a, b)
    return worst


def main() -> None:
    it_should_have_a_complete_profile_for_every_subject()
    it_should_not_put_unsupported_numbers_in_profiles()
    it_should_build_subject_bodies_that_pass_the_final_gate()
    worst = it_should_keep_same_category_bodies_distinct()
    print("SUBJECT PROFILE TESTS: PASS")
    print(f"subjects={len(SUBJECT_PROFILES)} max same-category similarity by category: {worst}")


if __name__ == "__main__":
    main()
