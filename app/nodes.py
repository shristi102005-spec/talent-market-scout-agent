from app.state import AgentState


def validate_input(state: AgentState) -> dict:

    role = state["role"].strip()
    location = state["location"].strip()

    updates = {
    "clarification_needed": False,
    "clarification_questions": [],
    "clarification_fields": [],
    "errors": []
    }

    # Check missing required inputs
    missing_fields = []

    if not role:
       missing_fields.append("job role")

    if not location:
       missing_fields.append("job location")

    if missing_fields:
       updates["errors"].append(
           f"Missing required information: {', '.join(missing_fields)}."
       )

       updates["clarification_needed"] = True
       updates["clarification_fields"] = missing_fields

       for field in missing_fields:
        updates["clarification_questions"].append(
        f"Please provide your {field}."
    
       )
    # Detect genuinely ambiguous job titles
    ambiguous_roles = {
        "engineer",
        "developer",
        "analyst",
        "designer",
        "scientist"
    }

    if role.lower() in ambiguous_roles and not missing_fields:
        updates["clarification_needed"] = True
        updates["clarification_fields"] = ["ambiguous role"]

        updates["clarification_questions"].append(
           f"Which specialization of {role} are you interested in?"
        )
    return updates
