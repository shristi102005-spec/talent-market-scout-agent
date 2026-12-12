
from typing import Any, Literal

from pydantic import BaseModel, Field


class MarketInsight(BaseModel):
    insight: str = Field(
        description="An evidence-based observation about the job market."
    )
    confidence: Literal["High", "Medium", "Low"]
    supporting_postings: int = Field(ge=0)


class SkillDemand(BaseModel):
    skill: str
    posting_count: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)


class TopEmployer(BaseModel):
    company: str
    posting_count: int = Field(ge=0)


class JobRecommendation(BaseModel):
    job_title: str
    salary_band: str = Field(
        description=(
            "Evidence-backed salary range with currency and period, "
            "or Not disclosed."
        )
    )
    top_skills: list[str] = Field(default_factory=list)


class CompensationAnalysis(BaseModel):
    currency: str
    salary_period: str
    minimum_salary: float | None = None
    median_salary: float | None = None
    maximum_salary: float | None = None
    first_quartile: float | None = None
    third_quartile: float | None = None
    postings_disclosing_pay: int = Field(ge=0)
    total_postings_analyzed: int = Field(ge=0)
    pay_disclosure_percentage: float = Field(ge=0, le=100)
    limitations: list[str] = Field(default_factory=list)


class RecencyWindow(BaseModel):
    days: int = Field(gt=0)
    posting_count: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)


class RecencyAnalysis(BaseModel):
    total_postings_analyzed: int = Field(ge=0)
    date_available_count: int = Field(ge=0)
    unknown_date_count: int = Field(ge=0)
    future_date_count: int = Field(ge=0)

    windows: dict[str, RecencyWindow] = Field(
        default_factory=dict
    )

    methodology: str


class BatchAnalysis(BaseModel):
    batch_size: int = Field(gt=0)
    batch_count: int = Field(ge=0)
    batching_used: bool
    postings_processed: int = Field(ge=0)


class RunNotes(BaseModel):
    clarification_questions: list[str] = Field(default_factory=list)
    clarification_answers: list[str] = Field(default_factory=list)
    postings_analyzed: int = Field(ge=0)
    excluded_postings: int = Field(default=0, ge=0)
    search_history: list[dict[str, Any]] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class TalentMarketReport(BaseModel):
    role: str
    location: str

    executive_summary: str = Field(
        description="A concise 2-3 sentence market summary."
    )

    total_matching_jobs: int = Field(ge=0)
    postings_retrieved: int = Field(ge=0)
    relevant_postings: int = Field(ge=0)
    uncertain_postings: int = Field(ge=0)
    excluded_postings: int = Field(default=0, ge=0)

    skills_demand: list[SkillDemand] = Field(default_factory=list)
    market_insights: list[MarketInsight] = Field(default_factory=list)
    top_employers: list[TopEmployer] = Field(default_factory=list)

    compensation: CompensationAnalysis

    recency_analysis: RecencyAnalysis = Field(
        default_factory=lambda: RecencyAnalysis(
            total_postings_analyzed=0,
            date_available_count=0,
            unknown_date_count=0,
            future_date_count=0,
            windows={},
            methodology="Recency data was not supplied."
        )
    )

    batch_analysis: BatchAnalysis = Field(
        default_factory=lambda: BatchAnalysis(
            batch_size=200,
            batch_count=0,
            batching_used=False,
            postings_processed=0
        )
    )

    recommendations: list[JobRecommendation] = Field(
        default_factory=list
    )

    hiring_outlook: Literal[
        "Favourable", "Competitive", "Hard to fill"
    ]

    hiring_outlook_reason: str

    run_notes: RunNotes
