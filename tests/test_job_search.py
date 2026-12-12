
from app import job_search


def test_removes_duplicate_jobs_case_insensitive():
    jobs = [
        {
            "title": "Python Developer",
            "company": "ABC Tech",
            "location": "Bangalore",
            "url": ""
        },
        {
            "title": " python   developer ",
            "company": "abc tech",
            "location": "BANGALORE",
            "url": ""
        }
    ]

    result = job_search.deduplicate_job_listings(jobs)

    assert len(result) == 1


def test_keeps_different_jobs():
    jobs = [
        {
            "title": "Python Developer",
            "company": "ABC Tech",
            "location": "Bangalore",
            "url": ""
        },
        {
            "title": "Data Analyst",
            "company": "XYZ Tech",
            "location": "Delhi",
            "url": ""
        }
    ]

    result = job_search.deduplicate_job_listings(jobs)

    assert len(result) == 2


def test_removes_duplicate_urls():
    jobs = [
        {
            "title": "Python Developer",
            "company": "ABC",
            "location": "Bangalore",
            "url": "https://example.com/job/123?source=adzuna"
        },
        {
            "title": "Backend Engineer",
            "company": "XYZ",
            "location": "Delhi",
            "url": "https://example.com/job/123?source=other"
        }
    ]

    result = job_search.deduplicate_job_listings(jobs)

    assert len(result) == 1


def test_search_jobs_fetches_multiple_pages(monkeypatch):
    calls = []

    def fake_fetch(url, params, page_number):
        calls.append(page_number)

        return {
            "count": 45,
            "results": [
                {
                    "id": page_number * 10 + index,
                    "title": f"Python Developer {page_number}-{index}"
                }
                for index in range(10)
            ]
        }

    monkeypatch.setattr(
        job_search,
        "fetch_adzuna_page",
        fake_fetch
    )

    monkeypatch.setattr(
        job_search.os,
        "getenv",
        lambda key: "test-value"
    )

    result = job_search.search_jobs(
        role="Python Developer",
        location="Bangalore",
        results_per_page=10,
        max_pages=3
    )

    assert calls == [1, 2, 3]
    assert len(result["results"]) == 30
    assert result["count"] == 45
    assert result["pages_fetched"] == 3
    assert result["_market_currency"] == "INR"


def test_search_jobs_stops_when_page_is_not_full(monkeypatch):
    calls = []

    def fake_fetch(url, params, page_number):
        calls.append(page_number)

        return {
            "count": 5,
            "results": [
                {"id": index, "title": f"Job {index}"}
                for index in range(5)
            ]
        }

    monkeypatch.setattr(
        job_search,
        "fetch_adzuna_page",
        fake_fetch
    )

    monkeypatch.setattr(
        job_search.os,
        "getenv",
        lambda key: "test-value"
    )

    result = job_search.search_jobs(
        role="Python Developer",
        location="Bangalore",
        results_per_page=10,
        max_pages=5
    )

    assert calls == [1]
    assert len(result["results"]) == 5
    assert result["pages_fetched"] == 1


def test_search_jobs_respects_maximum_page_limit(monkeypatch):
    calls = []

    def fake_fetch(url, params, page_number):
        calls.append(page_number)

        return {
            "count": 1000,
            "results": [
                {"id": page_number, "title": f"Job {page_number}"}
            ]
        }

    monkeypatch.setattr(
        job_search,
        "fetch_adzuna_page",
        fake_fetch
    )

    monkeypatch.setattr(
        job_search.os,
        "getenv",
        lambda key: "test-value"
    )

    result = job_search.search_jobs(
        role="Python Developer",
        location="Bangalore",
        results_per_page=1,
        max_pages=100
    )

    assert len(calls) == 15
    assert result["pages_fetched"] == 15
