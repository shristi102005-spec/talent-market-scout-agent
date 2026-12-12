
from langchain.tools import tool

from app.job_search import search_jobs, extract_job_listings


@tool
def search_jobs_tool(
    role: str,
    location: str,
    results_per_page: int = 5,
    max_pages: int = 1
) -> dict:
    """
    Search real job postings using the Adzuna jobs API.

    Args:
        role: Job title or role to search for.
        location: City or location where jobs are required.
        results_per_page: Number of postings per page, maximum 20.
        max_pages: Number of result pages to fetch, maximum 15.
    """

    try:
        api_response = search_jobs(
            role=role,
            location=location,
            results_per_page=results_per_page,
            max_pages=max_pages
        )

        job_listings = extract_job_listings(api_response)

        return {
            "success": True,
            "total_jobs_found": api_response.get("count", 0),
            "retrieved_jobs": len(job_listings),
            "pages_fetched": api_response.get("pages_fetched", 1),
            "job_listings": job_listings,
            "error": None
        }

    except Exception as error:
        return {
            "success": False,
            "total_jobs_found": 0,
            "retrieved_jobs": 0,
            "pages_fetched": 0,
            "job_listings": [],
            "error": str(error)
        }
