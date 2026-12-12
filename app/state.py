
from typing import Annotated, TypedDict, NotRequired, Any

from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage


class JobListing(TypedDict):
    title: str
    company: str
    location: str
    salary_min: NotRequired[float | None]
    salary_max: NotRequired[float | None]
    description: NotRequired[str]
    url: NotRequired[str]
    currency: NotRequired[str]
    country: NotRequired[str]
    created: NotRequired[str]


class AgentState(TypedDict):
    # User input
    role: str
    location: str
    messages: Annotated[list[AnyMessage], add_messages]

    # Input validation and clarification
    clarification_needed: bool
    clarification_questions: list[str]
    clarification_response: NotRequired[str]
    clarification_fields: NotRequired[list[str]]
    clarification_history: list[dict[str, str]]

    # Job search
    search_attempts: int
    tool_call_count: int
    job_listings: list[JobListing]
    total_jobs_found: int
    search_history: NotRequired[list[dict[str, Any]]]

    # Relevance filtering
    relevant_jobs: NotRequired[list[JobListing]]
    uncertain_jobs: NotRequired[list[JobListing]]
    excluded_jobs: NotRequired[list[JobListing]]
    relevance_summary: NotRequired[dict[str, Any]]

    # Market analysis
    skills_demand: list[dict[str, Any]]
    compensation_analysis: dict[str, Any]
    market_assessment: str

    # Final output
    final_report_json: dict[str, Any]
    final_report_markdown: str

    # Error handling
    errors: list[str]
