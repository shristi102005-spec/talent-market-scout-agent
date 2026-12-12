
from app.search_planner import (
    build_search_plan,
    get_next_search_query
)


def test_build_data_analyst_search_plan():
    plan = build_search_plan("Data Analyst", "Bangalore")

    assert plan["requested_role"] == "Data Analyst"
    assert plan["location"] == "Bangalore"
    assert plan["maximum_attempts"] == 3
    assert len(plan["search_queries"]) == 3


def test_get_next_search_query():
    plan = build_search_plan("Data Analyst", "Bangalore")

    next_query = get_next_search_query(
        plan,
        ["Data Analyst"]
    )

    assert next_query == "Business Analyst"


def test_no_query_after_all_variants_used():
    plan = build_search_plan("Data Analyst", "Bangalore")

    next_query = get_next_search_query(
        plan,
        ["Data Analyst", "Business Analyst", "BI Analyst"]
    )

    assert next_query is None


def test_unknown_role_uses_original_query():
    plan = build_search_plan("Cybersecurity Engineer", "Delhi")

    assert plan["search_queries"] == ["Cybersecurity Engineer"]
