
from app import report_generator


def sample_report():
    return {
        "role": "Python Developer",
        "location": "Bangalore",
        "executive_summary": (
            "Python Developer opportunities were found in the retrieved sample. "
            "Python and SQL appeared frequently in the relevant postings."
        ),
        "total_matching_jobs": 100,
        "postings_retrieved": 2,
        "relevant_postings": 2,
        "uncertain_postings": 0,
        "excluded_postings": 0,
        "skills_demand": [
            {
                "skill": "Python",
                "posting_count": 2,
                "percentage": 100.0
            },
            {
                "skill": "SQL",
                "posting_count": 1,
                "percentage": 50.0
            }
        ],
        "market_insights": [
            {
                "insight": "Python appeared in both relevant postings.",
                "confidence": "High",
                "supporting_postings": 2
            }
        ],
        "top_employers": [
            {
                "company": "Company A",
                "posting_count": 2
            }
        ],
        "compensation": {
            "currency": "INR",
            "salary_period": "Not specified by source",
            "minimum_salary": 500000.0,
            "median_salary": 650000.0,
            "maximum_salary": 800000.0,
            "first_quartile": 650000.0,
            "third_quartile": 650000.0,
            "postings_disclosing_pay": 1,
            "total_postings_analyzed": 2,
            "pay_disclosure_percentage": 50.0,
            "limitations": [
                "Salary period was not disclosed."
            ]
        },
        "recommendations": [
            {
                "job_title": "Python Developer",
                "salary_band": "Not disclosed",
                "top_skills": ["Python", "SQL"]
            }
        ],
        "hiring_outlook": "Competitive",
        "hiring_outlook_reason": (
            "The limited retrieved sample does not establish overall market conditions."
        ),
        "run_notes": {
            "clarification_questions": [],
            "clarification_answers": [],
            "postings_analyzed": 2,
            "excluded_postings": 0,
            "search_history": [],
            "assumptions": [
                "Analysis uses retrieved postings only."
            ],
            "limitations": [
                "The sample is limited."
            ]
        }
    }


def sample_evidence():
    jobs = [
        {
            "title": "Python Developer",
            "company": "Company A",
            "description": "Python SQL FastAPI",
            "salary_min": None,
            "salary_max": None,
            "currency": "INR",
            "created": "2026-12-10",
            "url": "https://example.com/job-1"
        },
        {
            "title": "Python Developer",
            "company": "Company B",
            "description": "Python SQL Django",
            "salary_min": None,
            "salary_max": None,
            "currency": "INR",
            "created": "2026-12-11",
            "url": "https://example.com/job-2"
        }
    ]

    return {
        "role": "Python Developer",
        "location": "Bangalore",
        "total_matching_jobs": 100,
        "postings_retrieved": 2,
        "relevant_postings": 2,
        "uncertain_postings": 0,
        "excluded_postings": 0,
        "skills_demand": [
            {
                "skill": "Python",
                "posting_count": 2,
                "percentage": 100.0
            },
            {
                "skill": "SQL",
                "posting_count": 2,
                "percentage": 100.0
            }
        ],
        "top_employers": [
            {
                "company": "Company A",
                "posting_count": 1
            },
            {
                "company": "Company B",
                "posting_count": 1
            }
        ],
        "compensation": report_generator.analyze_compensation(jobs),
        "recency_analysis": report_generator.build_market_evidence(
            role="Python Developer",
            location="Bangalore",
            relevant_jobs=jobs,
            uncertain_jobs=[],
            total_jobs_found=100
        )["recency_analysis"],
        "batch_analysis": {
            "batch_size": 200,
            "batch_count": 1,
            "batching_used": False,
            "postings_processed": 2
        },
        "relevant_job_evidence": jobs,
        "uncertain_job_evidence": [],
        "clarification_questions": [],
        "clarification_answers": [],
        "search_history": []
    }


def test_format_report_markdown():
    report = sample_report()

    markdown = report_generator.format_report_markdown(report)

    assert "# Talent Market Report: Python Developer" in markdown
    assert "## Skills Demand" in markdown
    assert "**Python**: 2 postings (100.0%)" in markdown
    assert "## Market Insights" in markdown
    assert "## Top Employers" in markdown
    assert "Company A" in markdown
    assert "2 postings" in markdown
    assert "## Compensation Analysis" in markdown
    assert "## Hiring Outlook" in markdown
    assert "Competitive" in markdown
    assert "## Search History" in markdown


def test_generate_report_node(monkeypatch):
    report = sample_report()

    monkeypatch.setattr(
        report_generator,
        "build_market_evidence",
        lambda **kwargs: {
            "role": kwargs["role"],
            "location": kwargs["location"],
            "total_matching_jobs": kwargs["total_jobs_found"],
            "postings_retrieved": 2,
            "relevant_postings": 2,
            "uncertain_postings": 0,
            "excluded_postings": 0,
            "skills_demand": [
                {
                    "skill": "Python",
                    "posting_count": 2,
                    "percentage": 100.0
                }
            ],
            "top_employers": [
                {
                    "company": "Company A",
                    "posting_count": 2
                }
            ],
            "compensation": report["compensation"],
            "clarification_questions": [],
            "clarification_answers": []
        }
    )

    monkeypatch.setattr(
        report_generator,
        "generate_structured_report",
        lambda evidence: report
    )

    state = {
        "role": "Python Developer",
        "location": "Bangalore",
        "relevant_jobs": [{}, {}],
        "uncertain_jobs": [],
        "excluded_jobs": [],
        "job_listings": [{}, {}],
        "total_jobs_found": 100,
        "clarification_history": [],
        "search_history": []
    }

    result = report_generator.generate_report_node(state)

    assert "final_report_json" in result
    assert "final_report_markdown" in result
    assert result["final_report_json"]["role"] == "Python Developer"
    assert result["final_report_json"]["postings_retrieved"] == 2
    assert "## Skills Demand" in result["final_report_markdown"]
    assert "Company A" in result["final_report_markdown"]


def test_recommendations_use_only_evidence():
    evidence = sample_evidence()

    recommendations = (
        report_generator.build_deterministic_recommendations(evidence)
    )

    assert len(recommendations) == 1

    recommendation = recommendations[0]

    assert recommendation["job_title"] == "Python Developer"
    assert recommendation["salary_band"] == "Not disclosed"

    assert set(recommendation["top_skills"]).issubset(
        {"Python", "SQL", "FastAPI", "Django"}
    )

    assert "Java" not in recommendation["top_skills"]


def test_gemini_failure_returns_valid_fallback(monkeypatch):
    evidence = sample_evidence()

    class FailingModel:
        def invoke(self, prompt):
            raise RuntimeError("Simulated Gemini API failure")

    monkeypatch.setattr(
        report_generator,
        "structured_model",
        FailingModel()
    )

    report = report_generator.generate_structured_report(evidence)

    if hasattr(report, "model_dump"):
        report = report.model_dump()

    run_notes = report["run_notes"]

    if hasattr(run_notes, "model_dump"):
        run_notes = run_notes.model_dump()

    assert report["hiring_outlook"] == "Competitive"
    assert report["postings_retrieved"] == 2
    assert any(
        "Simulated Gemini API failure" in limitation
        for limitation in run_notes["limitations"]
    )