
from app.nodes import validate_input


def create_state(role, location):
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


# Test 1: Clear job role
state1 = create_state("Data Analyst", "Bangalore")
result1 = validate_input(state1)

print("TEST 1:", result1)


# Test 2: Ambiguous job role
state2 = create_state("Engineer", "Texas")
result2 = validate_input(state2)

print("TEST 2:", result2)


# Test 3: Missing location
state3 = create_state("Data Scientist", "")
result3 = validate_input(state3)

print("TEST 3:", result3)

# Test 4: Specific job title
state4 = create_state("Software Engineer", "Bangalore")
result4 = validate_input(state4)
print("TEST 4:", result4)


# Test 5: Generic scientist role
state5 = create_state("Scientist", "Delhi")
result5 = validate_input(state5)
print("TEST 5:", result5)


# Test 6: Specific developer role
state6 = create_state("Backend Developer", "Noida")
result6 = validate_input(state6)
print("TEST 6:", result6)
