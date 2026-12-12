
import os
import time
import re
from urllib.parse import urlsplit, urlunsplit

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.adzuna.com/v1/api"

MAX_RESULTS_PER_PAGE = 20
MAX_PAGES = 15
MAX_RETRIES = 3

COUNTRY_CONFIG = {
    "in": {
        "currency": "INR",
        "name": "India"
    },
    "us": {
        "currency": "USD",
        "name": "United States"
    }
}


def get_market_config(location: str) -> tuple[str, dict]:
    """Choose the Adzuna country endpoint using the requested location."""

    normalized = (location or "").casefold()

    us_locations = {
        "texas", "usa", "us", "united states",
        "austin", "dallas", "houston", "san antonio",
        "new york", "california", "florida",
        "seattle", "chicago", "boston"
    }

    if any(
        re.search(r"\b" + re.escape(place) + r"\b", normalized)
        for place in us_locations
    ):
        return "us", COUNTRY_CONFIG["us"]

    return "in", COUNTRY_CONFIG["in"]


def fetch_adzuna_page(
    url: str,
    params: dict,
    page_number: int
) -> dict:
    """Fetch one Adzuna page with bounded retries."""

    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=20
            )

            if response.status_code in [429, 500, 502, 503, 504]:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
                    continue

            response.raise_for_status()
            return response.json()

        except requests.exceptions.Timeout:
            if attempt == MAX_RETRIES - 1:
                raise RuntimeError(
                    f"Adzuna page {page_number} timed out "
                    f"after {MAX_RETRIES} attempts."
                )
            time.sleep(2 ** attempt)

        except requests.exceptions.ConnectionError:
            if attempt == MAX_RETRIES - 1:
                raise RuntimeError(
                    f"Could not connect to Adzuna while fetching "
                    f"page {page_number}."
                )
            time.sleep(2 ** attempt)

    raise RuntimeError(
        f"Adzuna page {page_number} failed after retries."
    )


def search_jobs(
    role: str,
    location: str,
    results_per_page: int = 5,
    max_pages: int = 1
) -> dict:
    """
    Search Adzuna with optional pagination.

    Defaults to one page to conserve API quota.
    Maximum: 15 pages, with up to 20 postings per page.
    """

    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        raise ValueError("Adzuna API credentials are missing.")

    country_code, market = get_market_config(location)

    search_url = f"{BASE_URL}/jobs/{country_code}/search"

    page_size = max(
        1,
        min(int(results_per_page), MAX_RESULTS_PER_PAGE)
    )

    page_limit = max(
        1,
        min(int(max_pages), MAX_PAGES)
    )

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": page_size,
        "what": role,
        "where": location,
        "content-type": "application/json"
    }

    all_results = []
    total_matching_jobs = 0
    pages_fetched = 0

    for page_number in range(1, page_limit + 1):
        # Adzuna expects the page number in the URL path.
        page_url = f"{search_url}/{page_number}"

        data = fetch_adzuna_page(
            url=page_url,
            params=params,
            page_number=page_number
        )

        page_results = data.get("results", [])

        if page_number == 1:
            total_matching_jobs = data.get("count", 0)

        pages_fetched += 1
        all_results.extend(page_results)

        # No more postings are available.
        if len(page_results) < page_size:
            break

    return {
        "count": total_matching_jobs,
        "results": all_results,
        "pages_fetched": pages_fetched,
        "requested_pages": page_limit,
        "results_per_page": page_size,
        "_market_currency": market["currency"],
        "_market_country": market["name"]
    }


def extract_job_listings(api_response: dict) -> list[dict]:
    """Convert Adzuna response objects into normalized job listings."""

    listings = []

    currency = api_response.get("_market_currency", "INR")
    country = api_response.get("_market_country", "India")

    for job in api_response.get("results", []):
        company = job.get("company") or {}
        location = job.get("location") or {}

        listing = {
            "title": job.get("title", ""),
            "company": company.get("display_name", ""),
            "location": location.get("display_name", ""),
            "salary_min": job.get("salary_min"),
            "salary_max": job.get("salary_max"),
            "description": job.get("description", ""),
            "url": job.get("redirect_url", ""),
            "currency": currency,
            "country": country,
            "created": job.get("created")
        }

        listings.append(listing)

    return listings


def normalize_text(value: str) -> str:
    """Normalize text for case-insensitive duplicate comparison."""

    return re.sub(
        r"\s+",
        " ",
        (value or "").strip()
    ).casefold()


def normalize_job_url(url: str) -> str:
    """Normalize a job URL by removing query parameters and fragments."""

    if not url or not url.strip():
        return ""

    try:
        parts = urlsplit(url.strip())

        return urlunsplit((
            parts.scheme.casefold(),
            parts.netloc.casefold(),
            parts.path.rstrip("/"),
            "",
            ""
        ))

    except ValueError:
        return url.strip().casefold()


def deduplicate_job_listings(jobs: list[dict]) -> list[dict]:
    """
    Remove duplicate jobs.

    Prefer normalized URLs as identifiers.
    If a URL is unavailable, use title + company + location.
    Preserve the first occurrence.
    """

    unique_jobs = []
    seen = set()

    for job in jobs:
        normalized_url = normalize_job_url(
            job.get("url", "")
        )

        if normalized_url:
            key = ("url", normalized_url)
        else:
            key = (
                "details",
                normalize_text(job.get("title", "")),
                normalize_text(job.get("company", "")),
                normalize_text(job.get("location", ""))
            )

        if key in seen:
            continue

        seen.add(key)
        unique_jobs.append(job)

    return unique_jobs
