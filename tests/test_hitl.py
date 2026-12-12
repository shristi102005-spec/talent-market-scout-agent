
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.state import AgentState
from app.graph import clarify_input


def test_human_in_the_loop_resume():
    builder = StateGraph(AgentState)

    builder.add_node("clarify", clarify_input)
    builder.add_edge(START, "clarify")
    builder.add_edge("clarify", END)

    workflow = builder.compile(checkpointer=MemorySaver())

    config = {
        "configurable": {
            "thread_id": "hitl-test-001"
        }
    }

    initial_state = {
        "role": "Engineer",
        "location": "Texas",
        "messages": [],
        "clarification_needed": True,
        "clarification_fields": ["ambiguous role"],
        "clarification_questions": [
            "Which specialization of Engineer are you interested in?"
        ],
        "clarification_history": []
    }

    # First invocation should pause for human input.
    paused_result = workflow.invoke(
        initial_state,
        config=config
    )

    assert "__interrupt__" in paused_result

    # Resume with the user's answer.
    final_result = workflow.invoke(
        Command(resume="Data Engineer"),
        config=config
    )

    assert final_result["role"] == "Data Engineer"
    assert final_result["location"] == "Texas"

    assert len(final_result["clarification_history"]) == 1

    assert (
        final_result["clarification_history"][0]["answer"]
        == "Data Engineer"
    )

    assert "Data Engineer" in final_result["messages"][-1].content
