
import json
import re

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from app.schemas import TalentMarketReport
from app.market_analysis import (
    analyze_compensation,
    analyze_skills_in_batches,
    build_market_evidence,
)

load_dotenv()

model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash"
)

structured_model = model.with_structured_output(
    TalentMarketReport
)


REPORT_SYSTEM_PROMPT = """
You are Talent Market Scout, an evidence-based labour market analyst.

Generate a structured report using only the supplied evidence.

STRICT EVIDENCE RULES:

1. Never invent jobs, employers, salaries, statistics, or market trends.
2. Distinguish total matching jobs from postings actually retrieved.
3. Base market insights on relevant postings only.
4. Treat uncertain postings separately.
5. Never assume a missing salary is zero.
6. Use null for unavailable numeric salary fields.
7. State limitations and assumptions transparently.
8. Hiring outlook must be exactly:
   Favourable, Competitive, or Hard to fill.
9. Every insight must include confidence and supporting posting count.
10. Executive summary must contain 2-3 sentences.
11. Use one currency and salary period consistently.
12. Never describe a small retrieved sample as representative.
13. Recommendations must be supported by retrieved job descriptions.
14. Never invent salary bands when salary data is unavailable.
15. Never describe salary values as annual or monthly unless
    the source explicitly confirms the period.
16. If salary period is unknown, explicitly state that it is unknown.
17. Skills demand must use supplied posting counts and percentages.
18. Never invent skills or their frequency.
19. Do not infer hiring outlook from total matching job count alone.
20. If evidence is insufficient to determine hiring conditions,
    choose the most cautious supported outlook and explain why.
21. Do not claim that the retrieved sample is representative.
22. Do not claim that a skill is common or dominant when it
    appears in only a small number of postings.
23. Employer names and posting counts must come from evidence.
24. Separate observed salary ranges from verified market salary bands.
25. Do not invent search attempts or clarification answers.
26. If there are no relevant postings, do not make positive
    or negative market-demand claims.
27. If there is no salary evidence, use null salary statistics.
28. Explain uncertainty rather than filling missing information.
29. Recency statistics must come from supplied recency evidence.
30. Never classify missing or future posting dates as recent.
31. Batch statistics must come from supplied batch evidence.
32. Do not invent additional batches or processed postings.
"""


def confidence_for_sample(sample_size: int) -> str:
    """Assign a cautious evidence-volume confidence label."""

    if sample_size >= 20:
        return "High"

    if sample_size >= 5:
        return "Medium"

    return "Low"


def build_deterministic_recommendations(
    evidence: dict
) -> list[dict]:
    """
    Build recommendations from actual job titles and descriptions.

    Skills and salary information are calculated independently
    for each title group.
    """

    jobs = evidence.get("relevant_job_evidence", [])

    grouped_jobs = {}

    for job in jobs:
        title = (job.get("title") or "").strip()

        if not title:
            continue

        key = re.sub(r"\s+", " ", title).casefold()

        if key not in grouped_jobs:
            grouped_jobs[key] = {
                "title": title,
                "jobs": []
            }

        grouped_jobs[key]["jobs"].append(job)

    recommendations = []

    sorted_groups = sorted(
        grouped_jobs.values(),
        key=lambda group: len(group["jobs"]),
        reverse=True
    )

    for group in sorted_groups[:5]:
        title_jobs = group["jobs"]

        skills = analyze_skills_in_batches(title_jobs)

        top_skills = [
            item["skill"]
            for item in skills[:5]
            if item["posting_count"] > 0
        ]

        compensation = analyze_compensation(title_jobs)

        minimum = compensation["minimum_salary"]
        maximum = compensation["maximum_salary"]
        currency = compensation["currency"]

        if (
            minimum is not None
            and maximum is not None
            and currency not in ("Mixed", "Not available")
        ):
            salary_band = (
                f"{currency} {minimum:,.2f}–{maximum:,.2f} "
                "(period not specified by source)"
            )
        else:
            salary_band = "Not disclosed"

        recommendations.append({
            "job_title": group["title"],
            "salary_band": salary_band,
            "top_skills": top_skills
        })

    return recommendations


def build_deterministic_insights(
    evidence: dict
) -> list[dict]:
    """Create market observations from calculated evidence only."""

    total = evidence.get("relevant_postings", 0)

    if total == 0:
        return []

    insights = []

    for skill in evidence.get("skills_demand", [])[:3]:
        count = skill["posting_count"]
        percentage = skill["percentage"]

        insights.append({
            "insight": (
                f"{skill['skill']} appears in {count} of "
                f"{total} relevant postings ({percentage}%)."
            ),
            "confidence": confidence_for_sample(count),
            "supporting_postings": count
        })

    employers = evidence.get("top_employers", [])

    if employers:
        employer = employers[0]

        insights.append({
            "insight": (
                f"{employer['company']} has the highest posting "
                f"count in the analyzed sample, with "
                f"{employer['posting_count']} postings."
            ),
            "confidence": confidence_for_sample(
                employer["posting_count"]
            ),
            "supporting_postings": employer["posting_count"]
        })

    recency = evidence.get("recency_analysis", {})
    last_30 = recency.get("windows", {}).get("last_30_days", {})

    if last_30:
        count = last_30.get("posting_count", 0)

        insights.append({
            "insight": (
                f"{count} of {total} relevant postings "
                "fall within the source-date 30-day window."
            ),
            "confidence": confidence_for_sample(count),
            "supporting_postings": count
        })

    compensation = evidence.get("compensation", {})
    disclosed = compensation.get("postings_disclosing_pay", 0)

    insights.append({
        "insight": (
            f"Pay information is disclosed in {disclosed} "
            f"of {total} relevant postings."
        ),
        "confidence": confidence_for_sample(disclosed),
        "supporting_postings": disclosed
    })

    return insights


def build_evidence_summary(evidence: dict) -> str:
    """Build a concise summary from deterministic evidence."""

    role = evidence["role"]
    location = evidence["location"]
    relevant = evidence["relevant_postings"]
    retrieved = evidence["postings_retrieved"]

    if relevant == 0:
        return (
            f"The search retrieved {retrieved} postings for "
            f"{role} in {location}, but none were classified "
            "as relevant. The available evidence is insufficient "
            "to draw conclusions about market demand or compensation."
        )

    top_skills = evidence.get("skills_demand", [])

    if top_skills:
        skill_text = (
            f"{top_skills[0]['skill']} was the most frequently "
            "identified skill in the relevant sample."
        )
    else:
        skill_text = (
            "No skills from the configured skill dictionary "
            "were identified in the relevant sample."
        )

    return (
        f"The search retrieved {retrieved} postings for "
        f"{role} in {location}, of which {relevant} were "
        f"classified as relevant. {skill_text}"
    )


def build_fallback_report(evidence: dict) -> dict:
    """
    Construct a valid report without depending on Gemini.

    All numeric market statistics come from Python analysis.
    """

    relevant = evidence["relevant_postings"]

    compensation = evidence["compensation"]

    run_notes = {
        "clarification_questions": evidence.get(
            "clarification_questions", []
        ),
        "clarification_answers": evidence.get(
            "clarification_answers", []
        ),
        "postings_analyzed": relevant,
        "excluded_postings": evidence.get("excluded_postings", 0),
        "search_history": evidence.get("search_history", []),
        "assumptions": [
            "Statistics describe the retrieved sample, not the entire labour market.",
            "Salary periods are not inferred when the source does not specify them."
        ],
        "limitations": [
            "The language model report-generation step was unavailable. "
            "A deterministic evidence-based report was generated instead."
        ]
    }

    if relevant == 0:
        outlook_reason = (
            "Insufficient relevant posting evidence is available "
            "to determine hiring conditions. Competitive is used "
            "as a cautious placeholder, not a measured conclusion."
        )
    else:
        outlook_reason = (
            "The available job postings do not independently "
            "establish a reliable hiring outlook. Competitive is "
            "used as a cautious placeholder."
        )

    return {
        "role": evidence["role"],
        "location": evidence["location"],
        "executive_summary": build_evidence_summary(evidence),
        "total_matching_jobs": evidence["total_matching_jobs"],
        "postings_retrieved": evidence["postings_retrieved"],
        "relevant_postings": relevant,
        "uncertain_postings": evidence["uncertain_postings"],
        "excluded_postings": evidence.get("excluded_postings", 0),
        "skills_demand": evidence.get("skills_demand", []),
        "market_insights": build_deterministic_insights(evidence),
        "top_employers": evidence.get("top_employers", []),
        "compensation": compensation,
        "recency_analysis": evidence["recency_analysis"],
        "batch_analysis": evidence["batch_analysis"],
        "recommendations": build_deterministic_recommendations(
            evidence
        ),
        "hiring_outlook": "Competitive",
        "hiring_outlook_reason": outlook_reason,
        "run_notes": run_notes
    }


def generate_structured_report(evidence: dict) -> dict:
    """
    Generate a structured report and reconcile factual fields.

    If Gemini fails, return a deterministic fallback report.
    """

    fallback = build_fallback_report(evidence)

    prompt = f"""
{REPORT_SYSTEM_PROMPT}

MARKET RESEARCH EVIDENCE:

{json.dumps(evidence, indent=2, default=str)}

Generate the TalentMarketReport now.
Follow the required schema exactly.
"""

    try:
        report = structured_model.invoke(prompt)

        result = (
            report.model_dump()
            if hasattr(report, "model_dump")
            else dict(report)
        )

        # Reconcile all factual statistics from Python evidence.
        result["role"] = evidence["role"]
        result["location"] = evidence["location"]

        result["total_matching_jobs"] = evidence["total_matching_jobs"]
        result["postings_retrieved"] = evidence["postings_retrieved"]
        result["relevant_postings"] = evidence["relevant_postings"]
        result["uncertain_postings"] = evidence["uncertain_postings"]
        result["excluded_postings"] = evidence.get("excluded_postings", 0)

        result["skills_demand"] = evidence.get("skills_demand", [])
        result["top_employers"] = evidence.get("top_employers", [])
        result["compensation"] = evidence["compensation"]

        result["recency_analysis"] = evidence["recency_analysis"]
        result["batch_analysis"] = evidence["batch_analysis"]

        # These fields are deterministic, not model-generated.
        result["executive_summary"] = fallback["executive_summary"]
        result["market_insights"] = fallback["market_insights"]
        result["recommendations"] = fallback["recommendations"]

        run_notes = result.get("run_notes", {})

        run_notes["clarification_questions"] = evidence.get(
            "clarification_questions", []
        )
        run_notes["clarification_answers"] = evidence.get(
            "clarification_answers", []
        )
        run_notes["postings_analyzed"] = evidence["relevant_postings"]
        run_notes["excluded_postings"] = evidence.get(
            "excluded_postings", 0
        )
        run_notes["search_history"] = evidence.get("search_history", [])

        run_notes.setdefault("assumptions", [])
        run_notes.setdefault("limitations", [])

        run_notes["assumptions"].append(
            "Market statistics describe the retrieved sample, "
            "not the entire labour market."
        )

        result["run_notes"] = run_notes

        # A zero-posting sample cannot support a firm outlook.
        if evidence["relevant_postings"] == 0:
            result["hiring_outlook"] = "Competitive"
            result["hiring_outlook_reason"] = (
                "Insufficient relevant posting evidence is available "
                "to determine hiring conditions. This is a cautious "
                "placeholder, not a measured market conclusion."
            )

        validated_report = TalentMarketReport.model_validate(result)

        return validated_report.model_dump()

    except Exception as error:
        fallback["run_notes"]["limitations"].append(
            f"Structured report generation error: {str(error)}"
        )

        validated_fallback = TalentMarketReport.model_validate(fallback)

        return validated_fallback.model_dump()


def format_report_markdown(report: dict) -> str:
    """Convert the structured report into readable Markdown."""

    compensation = report["compensation"]
    run_notes = report["run_notes"]

    recency = report.get("recency_analysis", {})
    batch = report.get("batch_analysis", {})

    lines = [
        f"# Talent Market Report: {report['role']}",
        f"**Location:** {report['location']}",
        "",
        "## Executive Summary",
        report["executive_summary"],
        "",
        "## Market Overview",
        f"- Total matching jobs: {report['total_matching_jobs']}",
        f"- Postings retrieved: {report['postings_retrieved']}",
        f"- Relevant postings: {report['relevant_postings']}",
        f"- Uncertain postings: {report['uncertain_postings']}",
        f"- Excluded postings: {report.get('excluded_postings', 0)}",
        "",
        "## Skills Demand"
    ]

    for skill in report["skills_demand"]:
        lines.append(
            f"- **{skill['skill']}**: "
            f"{skill['posting_count']} postings "
            f"({skill['percentage']}%)"
        )

    lines.extend(["", "## Market Insights"])

    for insight in report["market_insights"]:
        lines.append(
            f"- {insight['insight']} "
            f"(Confidence: {insight['confidence']}; "
            f"Evidence: {insight['supporting_postings']} postings)"
        )

    lines.extend(["", "## Top Employers"])

    for employer in report["top_employers"]:
        lines.append(
            f"- **{employer['company']}**: "
            f"{employer['posting_count']} postings"
        )

    lines.extend([
        "",
        "## Compensation Analysis",
        f"- Currency: {compensation['currency']}",
        f"- Salary period: {compensation['salary_period']}",
        f"- Minimum: {compensation['minimum_salary']}",
        f"- Median: {compensation['median_salary']}",
        f"- Maximum: {compensation['maximum_salary']}",
        f"- First quartile: {compensation['first_quartile']}",
        f"- Third quartile: {compensation['third_quartile']}",
        f"- Pay disclosure: {compensation['pay_disclosure_percentage']}%",
        "",
        "### Compensation Limitations"
    ])

    for item in compensation.get("limitations", []):
        lines.append(f"- {item}")

    lines.extend([
        "",
        "## Posting Recency Analysis",
        f"- Postings analyzed: {recency.get('total_postings_analyzed', 0)}",
        f"- Dates available: {recency.get('date_available_count', 0)}",
        f"- Unknown dates: {recency.get('unknown_date_count', 0)}",
        f"- Future-dated postings: {recency.get('future_date_count', 0)}"
    ])

    for window_name, window in recency.get("windows", {}).items():
        label = window_name.replace("_", " ").title()

        lines.append(
            f"- {label}: {window['posting_count']} postings "
            f"({window['percentage']}%)"
        )

    if recency.get("methodology"):
        lines.append(f"- Methodology: {recency['methodology']}")

    lines.extend([
        "",
        "## Batch Processing",
        f"- Batch size: {batch.get('batch_size', 200)}",
        f"- Number of batches: {batch.get('batch_count', 0)}",
        f"- Batching used: {batch.get('batching_used', False)}",
        f"- Postings processed: {batch.get('postings_processed', 0)}",
        "",
        "## Recommendations"
    ])

    for recommendation in report["recommendations"]:
        lines.append(f"### {recommendation['job_title']}")
        lines.append(
            f"- Salary band: {recommendation['salary_band']}"
        )
        lines.append(
            f"- Top skills: {', '.join(recommendation['top_skills']) or 'Not identified'}"
        )

    lines.extend([
        "",
        "## Hiring Outlook",
        f"**{report['hiring_outlook']}**",
        report["hiring_outlook_reason"],
        "",
        "## Run Notes",
        f"- Postings analyzed: {run_notes['postings_analyzed']}",
        f"- Excluded postings: {run_notes.get('excluded_postings', 0)}",
        "",
        "### Clarification History"
    ])

    questions = run_notes.get("clarification_questions", [])
    answers = run_notes.get("clarification_answers", [])

    if questions:
        for index, question in enumerate(questions):
            answer = (
                answers[index]
                if index < len(answers)
                else "Not recorded"
            )

            lines.append(f"- Question: {question}")
            lines.append(f"  - Answer: {answer}")
    else:
        lines.append("- No clarification required.")

    lines.extend(["", "### Search History"])

    search_history = run_notes.get("search_history", [])

    if search_history:
        for item in search_history:
            status = "Success" if item.get("success") else "Failed"

            lines.append(
                f"- Query: {item.get('query', 'Not recorded')} "
                f"| Status: {status} "
                f"| Retrieved: {item.get('retrieved_jobs', 0)}"
            )
    else:
        lines.append("- No search history recorded.")

    lines.extend(["", "### Assumptions and Limitations"])

    for item in run_notes.get("assumptions", []):
        lines.append(f"- {item}")

    for item in run_notes.get("limitations", []):
        lines.append(f"- {item}")

    return "\n".join(lines)


def generate_report_node(state: dict) -> dict:
    """Generate the final structured market report."""

    try:
        relevant_jobs = state.get("relevant_jobs", [])
        uncertain_jobs = state.get("uncertain_jobs", [])
        excluded_jobs = state.get("excluded_jobs", [])

        clarification_history = state.get(
            "clarification_history", []
        )

        clarification_questions = [
            item.get("question", "")
            for item in clarification_history
            if item.get("question")
        ]

        clarification_answers = [
            item.get("answer", "")
            for item in clarification_history
            if item.get("answer")
        ]

        evidence = build_market_evidence(
            role=state["role"],
            location=state["location"],
            relevant_jobs=relevant_jobs,
            uncertain_jobs=uncertain_jobs,
            total_jobs_found=state.get("total_jobs_found", 0),
            clarification_questions=clarification_questions,
            clarification_answers=clarification_answers
        )

        evidence["postings_retrieved"] = len(
            state.get("job_listings", [])
        )

        evidence["excluded_postings"] = len(excluded_jobs)

        evidence["search_history"] = state.get(
            "search_history", []
        )

        report = generate_structured_report(evidence)
        markdown_report = format_report_markdown(report)

        return {
            "final_report_json": report,
            "final_report_markdown": markdown_report
        }

    except Exception as error:
        return {
            "errors": state.get("errors", []) + [
                f"Report generation failed: {str(error)}"
            ]
        }
