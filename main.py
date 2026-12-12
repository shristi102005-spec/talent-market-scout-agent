from app.graph import graph
from langgraph.types import Command


def create_initial_state(role, location):
    return {
        "role": role,
        "location": location,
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


# Test 1: Clear input
print("\n--- TEST 1: Clear Input ---")

state1 = create_initial_state("Data Analyst", "Bangalore")

config1 = {
    "configurable": {"thread_id": "test-1"}
}

result1 = graph.invoke(state1, config=config1)

print("Final state:", result1)


# Test 2: Ambiguous input with human clarification
print("\n--- TEST 2: Human-in-the-Loop ---")

state2 = create_initial_state("Engineer", "Texas")

config2 = {
    "configurable": {"thread_id": "test-2"}
}

# First execution: graph pauses at interrupt
result2 = graph.invoke(state2, config=config2)

# Display the question
if result2.get("__interrupt__"):
    question = result2["__interrupt__"][0].value

    print("\nAgent asks:", question)

    # Collect human response
    answer = input("Your answer: ")

    # Resume the paused graph
    resumed_result = graph.invoke(
        Command(resume=answer),
        config=config2
    )

    print("\nResumed final state:", resumed_result)
    
# Test 3: Both role and location missing
print("\n--- TEST 3: Missing Inputs ---")

state3 = create_initial_state("", "")

config3 = {
    "configurable": {"thread_id": "test-3"}
}

result3 = graph.invoke(state3, config=config3)

if result3.get("__interrupt__"):
    question1 = result3["__interrupt__"][0].value
    print("\nAgent asks:", question1)

    answer1 = input("Your answer: ")

    result3 = graph.invoke(
        Command(resume=answer1),
        config=config3
    )

    question2 = result3["__interrupt__"][0].value
    print("\nAgent asks:", question2)

    answer2 = input("Your answer: ")

    result3 = graph.invoke(
        Command(resume=answer2),
        config=config3
    )

print("\nFinal state:", result3)   