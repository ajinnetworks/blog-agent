"""Topic exclusion policy shared by the writer, trend agent and Safe Mode pool.

Kept free of LLM/SDK imports so tests can check the Safe Mode topic pool
against the same policy the writer applies before generating a post.
"""

EXCLUDE_KEYWORDS = ["금융", "카드결제", "핀테크", "은행", "주식", "암호화폐", "보험", "대출", "신용카드", "페이먼트", "푸드테크", "외식", "식품", "음식점", "프랜차이즈", "배달", "요식업", "카페", "레스토랑", "조리", "패션", "의류", "화장품", "뷰티", "쇼핑몰", "이커머스", "온라인쇼핑"]


def is_valid_topic(topic: str) -> bool:
    return not any(kw in topic for kw in EXCLUDE_KEYWORDS)
