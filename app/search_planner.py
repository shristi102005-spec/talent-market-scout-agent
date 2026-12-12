
from typing import Any


ROLE_VARIANTS = {
    "data analyst": [
        "Data Analyst",
        "Business Analyst",
        "BI Analyst",
        "Reporting Analyst"
    ],
    "data engineer": [
        "Data Engineer",
        "ETL Developer",
        "Big Data Engineer",
        "Analytics Engineer"
    ],
    "software engineer": [
        "Software Engineer",
        "Software Developer",
        "Backend Developer",
        "Full Stack Developer"
    ],
    "machine learning engineer": [
        "Machine Learning Engineer",
        "ML Engineer",
        "AI Engineer",
        "Applied ML Engineer"
    ],
    "ai engineer": [
        "AI Engineer",
        "Machine Learning Engineer",
        "Generative AI Engineer",
        "LLM Engineer"
    ]
}


def build_search_plan(
    role: str,
    location: str,
    target_postings: int = 20
) -> dict[str, Any]:
    """
    Build a bounded job-search plan with role variants.
    """
    normalized_role = role.strip().casefold()

    variants = ROLE_VARIANTS.get(
        normalized_role,
        [role.strip()]
    )

    return {
        "requested_role": role.strip(),
        "location": location.strip(),
        "target_postings": max(1, target_postings),
        "search_queries": variants[:3],
        "maximum_attempts": 3,
        "broaden_when_below": min(5, target_postings)
    }


def get_next_search_query(
    search_plan: dict[str, Any],
    completed_queries: list[str]
) -> str | None:
    """
    Return the next unused query, if available.
    """
    for query in search_plan["search_queries"]:
        if query.casefold() not in {
            item.casefold() for item in completed_queries
        }:
            return query

    return None
