
import json

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, ToolMessage

from app.tools import search_jobs_tool
from app.job_search import deduplicate_job_listings
from app.relevance import filter_job_listings
from app.search_planner import build_search_plan

load_dotenv()

# One Gemini tool invocation can orchestrate up to three API searches.
MAX_TOOL_CALLS = 1
MAX_SEARCH_ATTEMPTS = 3
RESULTS_PER_SEARCH = 10

model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash"
)

SYSTEM_PROMPT = """
You are Talent Market Scout, an evidence-based job market research agent.

1. Use the job search tool to retrieve real job postings.
2. Never invent jobs, companies, salaries or URLs.
3. Distinguish total matching jobs from retrieved postings.
4. Report missing salaries as Not disclosed.
5. If the tool returns success=False, explain the API failure.
6. Base your response only on available evidence.
7. Clearly mention limitations in the retrieved sample.
8. Do not claim that a search was successful if the tool failed.
9. Use the search results supplied by the tool.
10. Do not request repeated searches; the search tool manages
    bounded broadening automatically.
"""

model_with_tools = model.bind_tools([search_jobs_tool])


def agent_node(state):
    """Ask Gemini to decide whether job-search tool usage is needed."""
    messages = [
        ("system", SYSTEM_PROMPT)
    ] + state["messages"]

    response = model_with_tools.invoke(messages)

    return {
        "messages": [response]
    }


def execute_tools_node(state):
    """
    Execute the requested job-search tool.

    One tool invocation can trigger up to three planned API searches
    when fewer than five relevant postings are found.
    """

    last_message = state["messages"][-1]

    tool_messages = []
    all_jobs = list(state.get("job_listings", []))

    total_jobs = state.get("total_jobs_found", 0)
    current_count = state.get("tool_call_count", 0)
    search_attempts = state.get("search_attempts", 0)

    search_history = list(state.get("search_history", []))
    errors = list(state.get("errors", []))

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_call_id = tool_call["id"]

        if tool_name != "search_jobs_tool":
            result = {
                "success": False,
                "error": f"Unsupported tool: {tool_name}"
            }

        elif current_count >= MAX_TOOL_CALLS:
            result = {
                "success": False,
                "error": "Maximum Gemini tool invocation limit reached."
            }

        else:
            current_count += 1

            try:
                arguments = tool_call["args"]

                requested_role = arguments.get("role", state["role"])
                requested_location = arguments.get(
                    "location", state["location"]
                )

                results_per_page = min(
                   int(arguments.get(
                       "results_per_page",
                       RESULTS_PER_SEARCH
                    )),
                    RESULTS_PER_SEARCH
                )

                max_pages = max(
                    1,
                    min(int(arguments.get("max_pages", 1)), 15)
                )
                plan = build_search_plan(
                    role=requested_role,
                    location=requested_location,
                    target_postings=20
                )

                successful_searches = 0
                attempted_queries = []
                last_error = None

                for query in plan["search_queries"][
                    :MAX_SEARCH_ATTEMPTS
                ]:
                    if search_attempts >= MAX_SEARCH_ATTEMPTS:
                        break

                    attempted_queries.append(query)

                    search_result = search_jobs_tool.invoke({
                        "role": query,
                        "location": requested_location,
                        "results_per_page": results_per_page,
                        "max_pages": max_pages
                    })

                    search_attempts += 1

                    if not search_result.get("success"):
                        last_error = search_result.get(
                            "error",
                            "Job search failed."
                        )

                        search_history.append({
                            "query": query,
                            "success": False,
                            "retrieved_jobs": 0,
                            "error": last_error
                        })

                        # Do not broaden after an API/service failure.
                        break

                    successful_searches += 1

                    all_jobs.extend(
                        search_result.get("job_listings", [])
                    )

                    # Deduplicate before evaluating relevance.
                    all_jobs = deduplicate_job_listings(all_jobs)

                    relevance_result = filter_job_listings(
                        all_jobs,
                        requested_role
                    )

                    relevant_count = len(
                        relevance_result["relevant_jobs"]
                    )

                    total_jobs = max(
                        total_jobs,
                        search_result.get("total_jobs_found", 0)
                    )

                    search_history.append({
                        "query": query,
                        "success": True,
                        "retrieved_jobs": search_result.get(
                            "retrieved_jobs", 0
                        ),
                        "total_matching_jobs": search_result.get(
                            "total_jobs_found", 0
                        ),
                        "relevant_jobs_after_deduplication": relevant_count
                    })

                    # Stop broadening once sufficient relevant
                    # postings have been retrieved.
                    if relevant_count >= plan["broaden_when_below"]:
                        break

                final_relevance = filter_job_listings(
                    all_jobs,
                    requested_role
                )

                result = {
                    "success": successful_searches > 0,
                    "total_jobs_found": total_jobs,
                    "retrieved_jobs": len(all_jobs),
                    "relevant_jobs": len(
                        final_relevance["relevant_jobs"]
                    ),
                    "search_queries": attempted_queries,
                    "search_attempts": search_attempts,
                    "job_listings": all_jobs,
                    "search_history": search_history,
                    "error": last_error
                }

                if last_error:
                    errors.append(last_error)

            except Exception as error:
                result = {
                    "success": False,
                    "error": str(error)
                }
                errors.append(
                    f"Search orchestration failed: {str(error)}"
                )

        tool_messages.append(
            ToolMessage(
                content=json.dumps(result, default=str),
                tool_call_id=tool_call_id
            )
        )

    unique_jobs = deduplicate_job_listings(all_jobs)

    relevance_result = filter_job_listings(
        unique_jobs,
        state["role"]
    )

    return {
        "messages": tool_messages,
        "job_listings": unique_jobs,
        "total_jobs_found": total_jobs,
        "tool_call_count": current_count,
        "search_attempts": search_attempts,
        "search_history": search_history,
        "relevant_jobs": relevance_result["relevant_jobs"],
        "uncertain_jobs": relevance_result["uncertain_jobs"],
        "excluded_jobs": relevance_result["excluded_jobs"],
        "relevance_summary": relevance_result["relevance_summary"],
        "errors": errors
    }


def tool_limit_node(state):
    """Explain that the maximum number of Gemini tool invocations was reached."""
    return {
        "messages": [
            AIMessage(
                content=(
                    "The maximum Gemini tool invocation limit has been "
                    "reached. I will prepare the report using the "
                    "available search results."
                )
            )
        ],
        "errors": state.get("errors", []) + [
            "Gemini tool invocation limit reached."
        ]
    }
