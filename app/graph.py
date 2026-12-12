
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage

from app.state import AgentState
from app.nodes import validate_input
from app.agent import (
    agent_node,
    execute_tools_node,
    tool_limit_node,
    MAX_TOOL_CALLS
)
from app.report_generator import generate_report_node


def route_after_validation(state: AgentState) -> str:
    if state["clarification_needed"]:
        return "clarify_input"
    return "agent"


def clarify_input(state: AgentState) -> dict:
    updates = {}

    history = list(state.get("clarification_history", []))

    role = state["role"]
    location = state["location"]

    for index, field in enumerate(state["clarification_fields"]):

        question = state["clarification_questions"][index]

        response = interrupt(question)

        answer = str(response).strip()

        history.append({
            "question": question,
            "answer": answer
        })

        if field in ["job role", "ambiguous role"]:
            role = answer

        elif field == "job location":
            location = answer

    updates["role"] = role
    updates["location"] = location

    updates["clarification_history"] = history

    updates["clarification_response"] = (
        history[-1]["answer"] if history else ""
    )

    updates["clarification_needed"] = False
    updates["clarification_questions"] = []
    updates["clarification_fields"] = []

    # Give the agent the corrected role and location.
    updates["messages"] = [
        HumanMessage(
            content=(
                f"Find relevant {role} jobs in {location}. "
                "Use the available job search tool to retrieve "
                "real job postings. Summarize the results using "
                "retrieved evidence only. Do not invent details."
            )
        )
    ]

    return updates


def route_after_agent(state: AgentState) -> str:
    last_message = state["messages"][-1]

    if last_message.tool_calls:
        if state.get("tool_call_count", 0) >= MAX_TOOL_CALLS:
            return "tool_limit"

        return "tools"

    return "generate_report"


builder = StateGraph(AgentState)

builder.add_node("validate_input", validate_input)
builder.add_node("clarify_input", clarify_input)
builder.add_node("agent", agent_node)
builder.add_node("tools", execute_tools_node)
builder.add_node("tool_limit", tool_limit_node)
builder.add_node("generate_report", generate_report_node)

builder.add_edge(START, "validate_input")

builder.add_conditional_edges(
    "validate_input",
    route_after_validation,
    {
        "clarify_input": "clarify_input",
        "agent": "agent"
    }
)

builder.add_edge("clarify_input", "validate_input")

builder.add_conditional_edges(
    "agent",
    route_after_agent,
    {
        "tools": "tools",
        "tool_limit": "tool_limit",
        "generate_report": "generate_report"
    }
)

builder.add_edge("tools", "agent")
builder.add_edge("tool_limit", "generate_report")
builder.add_edge("generate_report", END)

memory = MemorySaver()

graph = builder.compile(checkpointer=memory)
