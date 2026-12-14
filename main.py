from langgraph.types import Command
from langchain_core.messages import HumanMessage

from app.graph import graph


def create_initial_state(role: str, location: str) -> dict:
    return {
        "role": role,
        "location": location,
        "messages": [
            HumanMessage(
                content=(
                    f"Find relevant {role} jobs in {location}. "
                    "Use the available job search tool to retrieve "
                    "real job postings. Summarize the results using "
                    "retrieved evidence only. Do not invent details."
                )
            )
        ],
        "clarification_needed": False,
        "clarification_questions": [],
        "clarification_fields": [],
        "clarification_history": [],
        "search_attempts": 0,
        "tool_call_count": 0,
        "job_listings": [],
        "total_jobs_found": 0,
        "skills_demand": [],
        "compensation_analysis": {},
        "market_assessment": "",
        "final_report_json": {},
        "final_report_markdown": "",
        "errors": []
    }


def run_agent(role: str, location: str, thread_id: str) -> dict:
    state = create_initial_state(role, location)

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    print("\n--- TALENT MARKET SCOUT ---")
    print("Role:", role)
    print("Location:", location)

    result = graph.invoke(state, config=config)

    # Handle one or more human-in-the-loop interruptions.
    while result.get("__interrupt__"):
        for interruption in result["__interrupt__"]:
            print("\nCLARIFICATION REQUIRED:")
            print(interruption.value)

            answer = input("\nYour answer: ").strip()

            result = graph.invoke(
                Command(resume=answer),
                config=config
            )

            if result.get("__interrupt__"):
                break

    print("\n--- SEARCH SUMMARY ---")
    print("Final role:", result.get("role"))
    print("Final location:", result.get("location"))
    print("Jobs retrieved:", len(result.get("job_listings", [])))
    print("Total matching jobs:", result.get("total_jobs_found", 0))
    print("Relevant jobs:", len(result.get("relevant_jobs", [])))
    print("Uncertain jobs:", len(result.get("uncertain_jobs", [])))

    print("\n--- ERRORS ---")
    for error in result.get("errors", []):
        print("-", error)

    report = result.get("final_report_markdown", "")

    if report:
        print("\n--- FINAL MARKET REPORT ---")
        print(report)
    else:
        print("\nNo final report was generated.")

    
    # Save the actual run outputs for assessment submission.
    import json
    from pathlib import Path

    output_dir = Path("sample_runs")
    output_dir.mkdir(parents=True, exist_ok=True)

    (output_dir / f"{thread_id}.json").write_text(
        json.dumps(
            result.get("final_report_json", {}),
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        encoding="utf-8"
    )

    (output_dir / f"{thread_id}.md").write_text(
        report or "# No final report was generated.\n",
        encoding="utf-8"
    )

    print(f"\nSaved JSON: sample_runs/{thread_id}.json")
    print(f"Saved Markdown: sample_runs/{thread_id}.md")

    return result


if __name__ == "__main__":
    print("1. Clear input sample")
    print("2. Ambiguous input sample")

    choice = input("\nChoose sample (1 or 2): ").strip()

    if choice == "1":
        run_agent(
            role="Data Analyst",
            location="Bangalore",
            thread_id="sample-data-analyst-bangalore"
        )

    elif choice == "2":
        run_agent(
            role="Engineer",
            location="Texas",
            thread_id="sample-engineer-texas"
        )

    else:
        print("Invalid choice. Please run the program again.")
