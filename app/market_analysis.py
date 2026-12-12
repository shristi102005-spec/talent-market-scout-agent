
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from statistics import median
from typing import Any, Iterator


# Canonical skill names and their common variants.
SKILL_PATTERNS = {
    "Python": ["python"],
    "SQL": ["sql"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript"],
    "C++": ["c++"],
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning"],
    "Generative AI": ["generative ai", "gen ai"],
    "Large Language Models": ["large language model", "llm", "llms"],
    "Natural Language Processing": ["natural language processing", "nlp"],
    "LangChain": ["langchain"],
    "Retrieval Augmented Generation": [
        "retrieval augmented generation",
        "retrieval-augmented generation",
        "rag"
    ],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "AWS": ["amazon web services", "aws"],
    "Microsoft Azure": ["microsoft azure", "azure"],
    "Google Cloud": ["google cloud", "gcp"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "React": ["react.js", "react"],
    "Node.js": ["node.js", "nodejs"],
    "Power BI": ["power bi"],
    "Tableau": ["tableau"],
    "Microsoft Excel": ["microsoft excel", "excel"],
    "Git": ["git", "github"],
    "Linux": ["linux"],
    "REST APIs": ["rest api", "restful api"],
}

DEFAULT_BATCH_SIZE = 200


def normalize_for_matching(text: str) -> str:
    """Normalize text for consistent phrase matching."""

    text = (text or "").casefold()
    text = re.sub(r"[^a-z0-9+#.]+", " ", text)

    return re.sub(r"\s+", " ", text).strip()


def contains_phrase(text: str, phrase: str) -> bool:
    """Check whether a normalized phrase occurs as a whole phrase."""

    normalized_text = normalize_for_matching(text)
    normalized_phrase = normalize_for_matching(phrase)

    if not normalized_phrase:
        return False

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(normalized_phrase)
        + r"(?![a-z0-9])"
    )

    return re.search(pattern, normalized_text) is not None


def iter_batches(
    items: list[Any],
    batch_size: int = DEFAULT_BATCH_SIZE
) -> Iterator[list[Any]]:
    """Yield consecutive batches without modifying the original list."""

    if batch_size < 1:
        raise ValueError("batch_size must be at least 1.")

    for start in range(0, len(items), batch_size):
        yield items[start:start + batch_size]


def analyze_skills(
    jobs: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Count each canonical skill at most once per job posting.

    Multiple mentions in one description do not increase
    that skill's posting count.
    """

    skill_counts = Counter()

    for job in jobs:
        text = " ".join([
            job.get("title", "") or "",
            job.get("description", "") or ""
        ])

        for canonical_skill, variants in SKILL_PATTERNS.items():
            if any(
                contains_phrase(text, variant)
                for variant in variants
            ):
                skill_counts[canonical_skill] += 1

    return [
        {
            "skill": skill,
            "posting_count": count,
            "percentage": round(
                count / len(jobs) * 100, 2
            ) if jobs else 0.0
        }
        for skill, count in skill_counts.most_common()
    ]


def analyze_skills_in_batches(
    jobs: list[dict[str, Any]],
    batch_size: int = DEFAULT_BATCH_SIZE
) -> list[dict[str, Any]]:
    """
    Analyze skills in batches and aggregate posting counts.

    Each job belongs to exactly one batch, so counts can be
    safely combined without double-counting across batches.
    """

    combined_counts = Counter()

    for batch in iter_batches(jobs, batch_size):
        batch_results = analyze_skills(batch)

        for item in batch_results:
            combined_counts[item["skill"]] += item["posting_count"]

    total_jobs = len(jobs)

    return [
        {
            "skill": skill,
            "posting_count": count,
            "percentage": round(
                count / total_jobs * 100, 2
            ) if total_jobs else 0.0
        }
        for skill, count in combined_counts.most_common()
    ]


def percentile(
    values: list[float],
    fraction: float
) -> float | None:
    """Calculate a percentile using linear interpolation."""

    if not values:
        return None

    ordered = sorted(values)

    if len(ordered) == 1:
        return float(ordered[0])

    position = (len(ordered) - 1) * fraction
    lower_index = int(position)
    upper_index = min(lower_index + 1, len(ordered) - 1)

    weight = position - lower_index

    result = (
        ordered[lower_index] * (1 - weight)
        + ordered[upper_index] * weight
    )

    return round(result, 2)


def float_is_finite(value: float) -> bool:
    """Return False for NaN and infinite values."""

    return value == value and abs(value) != float("inf")


def analyze_compensation(
    jobs: list[dict[str, Any]]
) -> dict[str, Any]:
    """
    Calculate salary statistics without mixing currencies.

    Salary period is not inferred when the source does not
    explicitly provide it.
    """

    salary_midpoints = []
    salary_lower_bounds = []
    salary_upper_bounds = []

    pay_disclosing_count = 0
    invalid_salary_count = 0

    currencies = {
        (job.get("currency") or "INR").upper()
        for job in jobs
    }

    currency = (
        next(iter(currencies))
        if len(currencies) == 1
        else "Mixed" if currencies
        else "Not available"
    )

    for job in jobs:
        raw_min = job.get("salary_min")
        raw_max = job.get("salary_max")

        try:
            salary_min = (
                float(raw_min) if raw_min is not None else None
            )
            salary_max = (
                float(raw_max) if raw_max is not None else None
            )
        except (TypeError, ValueError):
            invalid_salary_count += 1
            continue

        if salary_min is not None and (
            salary_min <= 0 or not float_is_finite(salary_min)
        ):
            salary_min = None

        if salary_max is not None and (
            salary_max <= 0 or not float_is_finite(salary_max)
        ):
            salary_max = None

        if (
            salary_min is not None
            and salary_max is not None
            and salary_max < salary_min
        ):
            invalid_salary_count += 1
            continue

        if salary_min is None and salary_max is None:
            continue

        pay_disclosing_count += 1

        lower = (
            salary_min if salary_min is not None else salary_max
        )
        upper = (
            salary_max if salary_max is not None else salary_min
        )

        salary_lower_bounds.append(lower)
        salary_upper_bounds.append(upper)
        salary_midpoints.append((lower + upper) / 2)

    total_jobs = len(jobs)

    disclosure_percentage = (
        pay_disclosing_count / total_jobs * 100
        if total_jobs else 0.0
    )

    limitations = [
        "Salary period is not specified by the source; "
        "values are source-reported."
    ]

    if len(currencies) > 1:
        limitations.append(
            "Multiple currencies were detected. Salary statistics "
            "are not calculated across mixed currencies."
        )

    if pay_disclosing_count == 0:
        limitations.append(
            "No valid salary information was available "
            "in the analyzed postings."
        )

    if invalid_salary_count:
        limitations.append(
            f"{invalid_salary_count} posting(s) contained "
            "invalid salary data."
        )

    can_calculate = len(currencies) <= 1

    return {
        "currency": currency,
        "salary_period": "Not specified by source",
        "minimum_salary": (
            round(min(salary_lower_bounds), 2)
            if salary_lower_bounds and can_calculate else None
        ),
        "median_salary": (
            round(median(salary_midpoints), 2)
            if salary_midpoints and can_calculate else None
        ),
        "maximum_salary": (
            round(max(salary_upper_bounds), 2)
            if salary_upper_bounds and can_calculate else None
        ),
        "first_quartile": (
            percentile(salary_midpoints, 0.25)
            if salary_midpoints and can_calculate else None
        ),
        "third_quartile": (
            percentile(salary_midpoints, 0.75)
            if salary_midpoints and can_calculate else None
        ),
        "postings_disclosing_pay": pay_disclosing_count,
        "total_postings_analyzed": total_jobs,
        "pay_disclosure_percentage": round(
            disclosure_percentage, 2
        ),
        "limitations": limitations
    }


def analyze_top_employers(
    jobs: list[dict[str, Any]],
    limit: int = 10
) -> list[dict[str, Any]]:
    """Count postings per employer."""

    employer_counts = Counter()

    for job in jobs:
        company = (job.get("company") or "").strip()

        if company:
            employer_counts[company] += 1

    return [
        {
            "company": company,
            "posting_count": count
        }
        for company, count in employer_counts.most_common(limit)
    ]


def parse_posting_date(value: Any) -> datetime | None:
    """
    Parse common posting-date formats into timezone-aware UTC.

    Invalid or missing dates return None instead of being guessed.
    """

    if not value:
        return None

    try:
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, date):
            parsed = datetime.combine(value, datetime.min.time())
        else:
            date_text = str(value).strip()

            if date_text.endswith("Z"):
                date_text = date_text[:-1] + "+00:00"

            parsed = datetime.fromisoformat(date_text)

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    except (TypeError, ValueError, OverflowError):
        return None


def analyze_recency(
    jobs: list[dict[str, Any]],
    reference_date: datetime | None = None
) -> dict[str, Any]:
    """
    Measure posting recency using the source's created date.

    Windows are cumulative: 7 days is included in 30 days,
    and 30 days is included in 90 days.
    """

    now = reference_date or datetime.now(timezone.utc)

    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    now = now.astimezone(timezone.utc)

    windows = {
        "last_7_days": 7,
        "last_30_days": 30,
        "last_90_days": 90
    }

    counts = {name: 0 for name in windows}
    unknown_date_count = 0
    future_date_count = 0

    for job in jobs:
        posting_date = parse_posting_date(job.get("created"))

        if posting_date is None:
            unknown_date_count += 1
            continue

        age = now - posting_date

        if age.total_seconds() < 0:
            future_date_count += 1
            continue

        for name, days in windows.items():
            if age <= timedelta(days=days):
                counts[name] += 1

    total_jobs = len(jobs)

    return {
        "total_postings_analyzed": total_jobs,
        "date_available_count": total_jobs - unknown_date_count,
        "unknown_date_count": unknown_date_count,
        "future_date_count": future_date_count,
        "windows": {
            name: {
                "days": days,
                "posting_count": counts[name],
                "percentage": round(
                    counts[name] / total_jobs * 100, 2
                ) if total_jobs else 0.0
            }
            for name, days in windows.items()
        },
        "methodology": (
            "Recency is calculated from source-provided posting dates. "
            "Windows are cumulative. Missing, invalid and future dates "
            "are not counted as recent."
        )
    }


def build_market_evidence(
    role: str,
    location: str,
    relevant_jobs: list[dict[str, Any]],
    uncertain_jobs: list[dict[str, Any]],
    total_jobs_found: int,
    clarification_questions: list[str] | None = None,
    clarification_answers: list[str] | None = None
) -> dict[str, Any]:
    """
    Build evidence for structured report generation.

    Skill analysis is performed in batches. Compensation and
    recency are calculated across the complete relevant sample.
    """

    batch_count = (
        (len(relevant_jobs) + DEFAULT_BATCH_SIZE - 1)
        // DEFAULT_BATCH_SIZE
    )

    skills = analyze_skills_in_batches(
        relevant_jobs,
        batch_size=DEFAULT_BATCH_SIZE
    )

    compensation = analyze_compensation(relevant_jobs)
    employers = analyze_top_employers(relevant_jobs)
    recency = analyze_recency(relevant_jobs)

    return {
        "role": role,
        "location": location,
        "total_matching_jobs": total_jobs_found,
        "postings_retrieved": (
            len(relevant_jobs) + len(uncertain_jobs)
        ),
        "relevant_postings": len(relevant_jobs),
        "uncertain_postings": len(uncertain_jobs),
        "skills_demand": skills,
        "top_employers": employers,
        "compensation": compensation,
        "recency_analysis": recency,
        "batch_analysis": {
            "batch_size": DEFAULT_BATCH_SIZE,
            "batch_count": batch_count,
            "batching_used": len(relevant_jobs) > DEFAULT_BATCH_SIZE,
            "postings_processed": len(relevant_jobs)
        },
        "relevant_job_evidence": [
            {
                "title": job.get("title", ""),
                "company": job.get("company", ""),
                "location": job.get("location", ""),
                "description": (
                    job.get("description", "") or ""
                )[:1500],
                "salary_min": job.get("salary_min"),
                "salary_max": job.get("salary_max"),
                "currency": job.get("currency"),
                "created": job.get("created"),
                "url": job.get("url", "")
            }
            for job in relevant_jobs
        ],
        "uncertain_job_evidence": [
            {
                "title": job.get("title", ""),
                "company": job.get("company", ""),
                "relevance_reason": job.get("relevance_reason", "")
            }
            for job in uncertain_jobs
        ],
        "clarification_questions": clarification_questions or [],
        "clarification_answers": clarification_answers or []
    }
