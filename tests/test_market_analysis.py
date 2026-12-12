
from datetime import datetime, timedelta, timezone

import pytest

from app.market_analysis import (
    analyze_skills,
    analyze_skills_in_batches,
    analyze_compensation,
    analyze_recency,
    build_market_evidence,
    iter_batches,
    parse_posting_date,
)


def test_iter_batches_splits_items_correctly():
    items = list(range(205))

    batches = list(iter_batches(items, batch_size=200))

    assert len(batches) == 2
    assert len(batches[0]) == 200
    assert len(batches[1]) == 5
    assert batches[0][0] == 0
    assert batches[1][-1] == 204


def test_iter_batches_rejects_invalid_batch_size():
    with pytest.raises(ValueError):
        list(iter_batches([1, 2, 3], batch_size=0))


def test_skill_is_counted_only_once_per_posting():
    jobs = [
        {
            "title": "Python Developer",
            "description": (
                "Python Python Python and SQL SQL "
                "for backend development."
            )
        },
        {
            "title": "Data Analyst",
            "description": "SQL and Python"
        }
    ]

    results = analyze_skills(jobs)

    counts = {
        item["skill"]: item["posting_count"]
        for item in results
    }

    assert counts["Python"] == 2
    assert counts["SQL"] == 2


def test_skill_variants_are_normalized():
    jobs = [
        {
            "title": "ML Engineer",
            "description": "Experience with machine learning."
        },
        {
            "title": "AI Engineer",
            "description": "Experience with ML."
        }
    ]

    results = analyze_skills(jobs)

    counts = {
        item["skill"]: item["posting_count"]
        for item in results
    }

    assert counts["Machine Learning"] == 2


def test_batch_skill_analysis_handles_205_postings():
    jobs = [
        {
            "title": "Python Developer",
            "description": "Python Python and SQL SQL"
        }
        for _ in range(205)
    ]

    results = analyze_skills_in_batches(
        jobs,
        batch_size=200
    )

    counts = {
        item["skill"]: item
        for item in results
    }

    assert counts["Python"]["posting_count"] == 205
    assert counts["SQL"]["posting_count"] == 205

    assert counts["Python"]["percentage"] == 100.0
    assert counts["SQL"]["percentage"] == 100.0


def test_batch_skill_analysis_handles_empty_input():
    assert analyze_skills_in_batches([]) == []


def test_compensation_statistics():
    jobs = [
        {
            "salary_min": 100,
            "salary_max": 100,
            "currency": "INR"
        },
        {
            "salary_min": 200,
            "salary_max": 200,
            "currency": "INR"
        },
        {
            "salary_min": 300,
            "salary_max": 300,
            "currency": "INR"
        },
        {
            "salary_min": 400,
            "salary_max": 400,
            "currency": "INR"
        }
    ]

    result = analyze_compensation(jobs)

    assert result["currency"] == "INR"
    assert result["minimum_salary"] == 100
    assert result["median_salary"] == 250
    assert result["maximum_salary"] == 400
    assert result["first_quartile"] == 175
    assert result["third_quartile"] == 325
    assert result["postings_disclosing_pay"] == 4
    assert result["pay_disclosure_percentage"] == 100.0


def test_compensation_does_not_mix_currencies():
    jobs = [
        {
            "salary_min": 100,
            "salary_max": 200,
            "currency": "INR"
        },
        {
            "salary_min": 1000,
            "salary_max": 2000,
            "currency": "USD"
        }
    ]

    result = analyze_compensation(jobs)

    assert result["currency"] == "Mixed"
    assert result["median_salary"] is None
    assert result["minimum_salary"] is None
    assert result["maximum_salary"] is None
    assert any(
        "Multiple currencies" in item
        for item in result["limitations"]
    )


def test_compensation_handles_missing_and_invalid_salaries():
    jobs = [
        {
            "salary_min": None,
            "salary_max": None,
            "currency": "INR"
        },
        {
            "salary_min": 500,
            "salary_max": 300,
            "currency": "INR"
        },
        {
            "salary_min": 100,
            "salary_max": 200,
            "currency": "INR"
        }
    ]

    result = analyze_compensation(jobs)

    assert result["postings_disclosing_pay"] == 1
    assert result["total_postings_analyzed"] == 3
    assert result["pay_disclosure_percentage"] == pytest.approx(
        33.33, abs=0.01
    )
    assert result["median_salary"] == 150
    assert any(
        "invalid salary data" in item
        for item in result["limitations"]
    )


def test_parse_posting_date_handles_utc_and_invalid_dates():
    parsed = parse_posting_date("2026-12-12T10:00:00Z")

    assert parsed is not None
    assert parsed.tzinfo == timezone.utc

    assert parse_posting_date("not-a-date") is None
    assert parse_posting_date(None) is None


def test_recency_analysis_uses_cumulative_windows():
    reference_date = datetime(
        2026, 12, 13, tzinfo=timezone.utc
    )

    jobs = [
        {"created": reference_date - timedelta(days=1)},
        {"created": reference_date - timedelta(days=10)},
        {"created": reference_date - timedelta(days=40)},
        {"created": reference_date - timedelta(days=100)},
        {"created": None},
        {"created": "invalid-date"},
        {"created": reference_date + timedelta(days=2)}
    ]

    result = analyze_recency(
        jobs,
        reference_date=reference_date
    )

    assert result["total_postings_analyzed"] == 7
    assert result["date_available_count"] == 5
    assert result["unknown_date_count"] == 2
    assert result["future_date_count"] == 1

    windows = result["windows"]

    assert windows["last_7_days"]["posting_count"] == 1
    assert windows["last_30_days"]["posting_count"] == 2
    assert windows["last_90_days"]["posting_count"] == 3

    assert windows["last_7_days"]["percentage"] == pytest.approx(
        14.29, abs=0.01
    )


def test_recency_analysis_handles_empty_input():
    result = analyze_recency([])

    assert result["total_postings_analyzed"] == 0
    assert result["unknown_date_count"] == 0

    for window in result["windows"].values():
        assert window["posting_count"] == 0
        assert window["percentage"] == 0.0


def test_market_evidence_reports_batch_metadata():
    jobs = [
        {
            "title": "Python Developer",
            "company": "ABC Tech",
            "location": "Bangalore",
            "description": "Python and SQL",
            "salary_min": 500000,
            "salary_max": 700000,
            "currency": "INR",
            "created": "2026-12-12T10:00:00Z",
            "url": f"https://example.com/job/{index}"
        }
        for index in range(205)
    ]

    evidence = build_market_evidence(
        role="Python Developer",
        location="Bangalore",
        relevant_jobs=jobs,
        uncertain_jobs=[],
        total_jobs_found=500
    )

    assert evidence["relevant_postings"] == 205
    assert evidence["batch_analysis"]["batch_size"] == 200
    assert evidence["batch_analysis"]["batch_count"] == 2
    assert evidence["batch_analysis"]["batching_used"] is True
    assert evidence["batch_analysis"]["postings_processed"] == 205
    assert evidence["skills_demand"][0]["posting_count"] == 205
