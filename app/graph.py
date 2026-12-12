from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver

from app.state import AgentState
from app.nodes import validate_input


def route_after_validation(state: AgentState) -> str:
    if state["clarification_needed"] or state["errors"]:
        return "clarify_input"

    return "end"


def clarify_input(state: AgentState) -> dict:
    
    updates = {}

    for field in state["clarification_fields"]:

        if field == "job role":
            question = "Please provide your job role."

        elif field == "job location":
            question = "Please provide your job location."

        elif field == "ambiguous role":
            question = state["clarification_questions"][
                state["clarification_fields"].index(field)
            ]

        else:
            continue

        response = interrupt(question)

        if field == "job role":
            updates["role"] = response.strip()

        elif field == "job location":
            updates["location"] = response.strip()

        elif field == "ambiguous role":
            updates["role"] = response.strip()

        updates["clarification_response"] = response

    updates["clarification_needed"] = False
    updates["clarification_questions"] = []
    updates["clarification_fields"] = []

    return updates


builder = StateGraph(AgentState)

# Register nodes
builder.add_node("validate_input", validate_input)
builder.add_node("clarify_input", clarify_input)

# Connect workflow
builder.add_edge(START, "validate_input")

builder.add_conditional_edges(
    "validate_input",
    route_after_validation,
    {
        "clarify_input": "clarify_input",
        "end": END
    }
)

builder.add_edge("clarify_input", "validate_input")

# Save graph state during interruptions
memory = MemorySaver()

# Compile graph with checkpointer
graph = builder.compile(checkpointer=memory)