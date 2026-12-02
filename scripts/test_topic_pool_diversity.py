"""Regression: the topic pool must contain enough *distinct* subjects.

Raw topic counts can overstate diversity: suffix-only variants of one subject
are treated as the same topic by the duplicate guard. This test clusters the
pool with the production similarity rule and checks the distinct count.
"""

import inspect

from agents.recent_topic_guard import PHASE3_TOPIC_POOL, guard_and_refill_topics, topic_similarity
from agents.safe_content_engine_v2 import CATEGORY_ORDER
from agents.topic_filter import is_valid_topic

# Use the production threshold so the test follows any change to it.
GUARD_THRESHOLD = inspect.signature(guard_and_refill_topics).parameters["threshold"].default
# Floors pinned to the expanded pool (180 subjects, 20 per category).
MIN_DISTINCT_SUBJECTS = 180
MIN_DISTINCT_PER_CATEGORY = 20


def count_distinct_subjects(topics: list[str], threshold: float = GUARD_THRESHOLD) -> int:
    """Union topics whose similarity meets the guard threshold; return cluster count."""
    parent = list(range(len(topics)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(topics)):
        for j in range(i + 1, len(topics)):
            if topic_similarity(topics[i], topics[j]) >= threshold:
                parent[find(i)] = find(j)
    return len({find(i) for i in range(len(topics))})


def it_should_collapse_suffix_only_variants() -> None:
    base = "AMR Fleet 교차로·Deadlock 교통제어"
    variants = [f"{base} 설계 시 사전 검증 기준", f"{base} 운영 안정화와 고장복구 설계 방법"]
    other = "웨이퍼 진공 Gripper 파손 감지 설계 시 사전 검증 기준"
    assert count_distinct_subjects(variants) == 1, variants
    assert count_distinct_subjects(variants + [other]) == 2


def it_should_keep_enough_distinct_subjects_overall() -> None:
    topics = [t for c in CATEGORY_ORDER for t in PHASE3_TOPIC_POOL[c]]
    distinct = count_distinct_subjects(topics)
    assert distinct >= MIN_DISTINCT_SUBJECTS, (
        f"distinct subjects {distinct} < {MIN_DISTINCT_SUBJECTS} (raw topics {len(topics)})"
    )


def it_should_keep_enough_distinct_subjects_per_category() -> None:
    per_category = {c: count_distinct_subjects(PHASE3_TOPIC_POOL[c]) for c in CATEGORY_ORDER}
    short = {c: n for c, n in per_category.items() if n < MIN_DISTINCT_PER_CATEGORY}
    assert not short, f"categories below {MIN_DISTINCT_PER_CATEGORY} distinct subjects: {short}"


def it_should_only_contain_topics_the_writer_accepts() -> None:
    # The writer skips excluded topics without refilling, so a rejected pool
    # entry shrinks the run and is picked again because it never gets published.
    rejected = [t for c in CATEGORY_ORDER for t in PHASE3_TOPIC_POOL[c] if not is_valid_topic(t)]
    assert not rejected, f"pool topics rejected by the writer's topic filter: {rejected}"


def main() -> None:
    it_should_collapse_suffix_only_variants()
    it_should_keep_enough_distinct_subjects_overall()
    it_should_keep_enough_distinct_subjects_per_category()
    it_should_only_contain_topics_the_writer_accepts()
    topics = [t for c in CATEGORY_ORDER for t in PHASE3_TOPIC_POOL[c]]
    print("TOPIC POOL DIVERSITY TESTS: PASS")
    print(f"raw topics={len(topics)} distinct subjects={count_distinct_subjects(topics)} threshold={GUARD_THRESHOLD}")


if __name__ == "__main__":
    main()
