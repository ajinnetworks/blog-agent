"""Regression: template-generated posts must keep the stricter final length gate.

Safe Mode Content Engine V2 renamed the provider from ``deterministic-enriched``
to ``safe-mode-content-engine-v2``. The final gate only recognised the
``deterministic`` prefix, so V2 template posts silently fell back to the looser
LLM minimum (1200 chars instead of 1500).
"""

from agents.content_enricher import enrich_post
from agents.content_quality import (
    MIN_CONTENT_CHARS,
    MIN_DETERMINISTIC_CHARS,
    evaluate_content_quality,
)

TEMPLATE_PROVIDERS = ("deterministic-enriched", "safe-mode-content-engine-v2")
LLM_PROVIDERS = ("llm", "gemini", "unknown")


def _post_with_length(provider: str, chars: int) -> dict:
    return {"generation_provider": provider, "content": "가" * chars}


def it_should_apply_strict_minimum_to_every_template_provider() -> None:
    for provider in TEMPLATE_PROVIDERS:
        result = evaluate_content_quality(_post_with_length(provider, 1300))
        assert result["min_chars"] == MIN_DETERMINISTIC_CHARS, (provider, result["min_chars"])
        assert any("본문 길이 부족" in i for i in result["issues"]), (provider, result["issues"])


def it_should_keep_llm_minimum_for_non_template_providers() -> None:
    for provider in LLM_PROVIDERS:
        result = evaluate_content_quality(_post_with_length(provider, 1300))
        assert result["min_chars"] == MIN_CONTENT_CHARS, (provider, result["min_chars"])
        assert not any("본문 길이 부족" in i for i in result["issues"]), (provider, result["issues"])


def it_should_gate_enriched_posts_with_strict_minimum_end_to_end() -> None:
    post = enrich_post({
        "title": "AMR Fleet 교차로 교통제어",
        "category": "물류자동화",
        "content": "짧은 초안",
        "source_topic": {"keyword": "AMR Fleet 교차로 교통제어", "category": "물류자동화"},
    })
    result = evaluate_content_quality(post)
    assert result["provider"] == "safe-mode-content-engine-v2", result["provider"]
    assert result["min_chars"] == MIN_DETERMINISTIC_CHARS, result["min_chars"]


def main() -> None:
    it_should_apply_strict_minimum_to_every_template_provider()
    it_should_keep_llm_minimum_for_non_template_providers()
    it_should_gate_enriched_posts_with_strict_minimum_end_to_end()
    print("CONTENT QUALITY PROVIDER GATE TESTS: PASS")


if __name__ == "__main__":
    main()
