
import re

from typing import Any


GENERIC_ROLE_WORDS = {
    "engineer",
    "engineering",
    "developer",
    "development",
    "analyst",
    "specialist",
    "manager",
    "senior",
    "junior",
    "lead",
    "associate",
    "intern",
    "internship",
    "job",
    "jobs",
    "role",
}

# Related roles are treated as uncertain, not automatically relevant.
RELATED_ROLE_HINTS = {
    "software": {
        "developer",
        "programmer",
        "backend",
        "frontend",
        "fullstack",
        "web",
    },
    "ml": {
        "data",
        "scientist",
        "research",
        "deep",
        "learning",
    },
    "ai": {
        "ml",
        "machine",
        "learning",
        "automation",
    },
}


def normalize_text(value: str) -> list[str]:
    """Normalize text and handle common multi-word technical terms."""

    value = (value or "").lower()
    value = value.replace("machine learning", "ml")
    value = value.replace("artificial intelligence", "ai")
    value = value.replace("full-stack", "fullstack")
    value = value.replace("front-end", "frontend")
    value = value.replace("back-end", "backend")

    return re.findall(r"[a-z0-9]+", value)


def get_role_terms(role: str) -> set[str]:
    """Extract meaningful terms from the requested role."""

    return {
        token
        for token in normalize_text(role)
        if token not in GENERIC_ROLE_WORDS
    }


def classify_job_relevance(
    job: dict[str, Any],
    requested_role: str
) -> tuple[str, str]:
    """
    Classify a posting as relevant, uncertain, or irrelevant.

    Exact role evidence is preferred.
    Related roles are preserved as uncertain.
    """

    role_terms = get_role_terms(requested_role)

    title = job.get("title", "") or ""
    description = job.get("description", "") or ""

    title_terms = set(normalize_text(title))
    description_terms = set(normalize_text(description))

    if not role_terms:
        return (
            "uncertain",
            "The requested role is too broad to verify relevance."
        )

    title_matches = role_terms.intersection(title_terms)
    description_matches = role_terms.intersection(description_terms)

    # Exact role-specific match in title.
    if title_matches == role_terms:
        return (
            "relevant",
            "The job title matches the requested role."
        )

    # Combined title and description evidence.
    combined_matches = title_matches.union(description_matches)

    if combined_matches == role_terms:
        return (
            "relevant",
            "The job title and description together match the requested role."
        )

    # Identify adjacent roles without treating them as exact matches.
    related_hints = set()

    for term in role_terms:
        related_hints.update(RELATED_ROLE_HINTS.get(term, set()))

    all_job_terms = title_terms.union(description_terms)

    if related_hints.intersection(all_job_terms):
        return (
            "uncertain",
            "The posting appears related to the requested role, "
            "but an exact match could not be verified."
        )

    if title_matches or description_matches:
        return (
            "uncertain",
            "The posting contains some matching role terms, "
            "but the match is incomplete."
        )

    return (
        "irrelevant",
        "No role-specific matching evidence was found."
    )


def filter_job_listings(
    jobs: list[dict[str, Any]],
    requested_role: str
) -> dict[str, Any]:
    """Separate postings into relevance categories."""

    relevant = []
    uncertain = []
    excluded = []

    for job in jobs:
        category, reason = classify_job_relevance(
            job,
            requested_role
        )

        classified_job = {
            **job,
            "relevance_reason": reason
        }

        if category == "relevant":
            relevant.append(classified_job)

        elif category == "uncertain":
            uncertain.append(classified_job)

        else:
            excluded.append(classified_job)

    return {
        "relevant_jobs": relevant,
        "uncertain_jobs": uncertain,
        "excluded_jobs": excluded,
        "relevance_summary": {
            "total": len(jobs),
            "relevant": len(relevant),
            "uncertain": len(uncertain),
            "excluded": len(excluded)
        }
    }
