
from app.state import AgentState

state: AgentState = {
    "role": "Data Analyst",
    "location": "Bangalore",
    "clarification_needed": False,
    "clarification_questions": [],
    "search_attempts": 0,
    "job_listings": [],
    "total_jobs_found": 0,
    "skills_demand": [],
    "compensation_analysis": {},
    "market_assessment": "",
    "final_report_json": {},
    "final_report_markdown": "",
    "errors": []
}

print("Agent state initialized successfully!")
print("Role:", state["role"])
print("Location:", state["location"])
