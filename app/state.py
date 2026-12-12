
from typing import TypedDict, NotRequired, Any


class JobListing(TypedDict):
    title: str
    company: str
    location: str
    salary_min: NotRequired[float | None]
    salary_max: NotRequired[float | None]
    description: NotRequired[str]
    url: NotRequired[str]


class AgentState(TypedDict):
    # User input
    role: str
    location: str

    # Input validation and clarification
    clarification_needed: bool
    clarification_questions: list[str]
    clarification_response: NotRequired[str]
    clarification_fields: NotRequired[list[str]]

    # Job search
    search_attempts: int
    job_listings: list[JobListing]
    total_jobs_found: int

    # Market analysis
    skills_demand: list[dict[str, Any]]
    compensation_analysis: dict[str, Any]
    market_assessment: str

    # Final output
    final_report_json: dict[str, Any]
    final_report_markdown: str

    # Error handling
    errors: list[str]
