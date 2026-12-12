
import json
from unittest.mock import patch

from langchain_core.messages import AIMessage, ToolMessage

from app.agent import execute_tools_node


def make_state(tool_call_id="test_call_1"):
    fake_message = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "search_jobs_tool",
                "args": {
                    "role": "Software Engineer",
                    "location": "Bangalore",
                    "results_per_page": 5
                },
                "id": tool_call_id,
                "type": "tool_call"
            }
        ]
    )

    return {
        "role": "Software Engineer",
        "location": "Bangalore",
        "messages": [fake_message],
        "job_listings": [],
        "total_jobs_found": 0,
        "tool_call_count": 0,
        "search_attempts": 0
    }


def test_execute_tools_node_success():

    fake_result = {
        "success": True,
        "total_jobs_found": 100,
        "retrieved_jobs": 2,
        "job_listings": [
            {
                "title": "Python Developer",
                "company": "ABC Tech",
                "location": "Bangalore",
                "salary_min": 500000,
                "salary_max": 800000,
                "description": "Python backend development",
                "url": "https://example.com/job1"
            },
            {
                "title": "Software Engineer",
                "company": "XYZ Tech",
                "location": "Bangalore",
                "salary_min": None,
                "salary_max": None,
                "description": "Software development",
                "url": "https://example.com/job2"
            }
        ],
        "error": None
    }

    state = make_state()

    with patch("app.agent.search_jobs_tool") as mock_tool:
        mock_tool.invoke.return_value = fake_result

        result = execute_tools_node(state)

    assert len(result["job_listings"]) == 2
    assert result["total_jobs_found"] == 100
    assert result["tool_call_count"] == 1

    # Three planned searches are attempted when relevant
    # postings remain below the threshold.
    assert result["search_attempts"] == 3
    assert mock_tool.invoke.call_count == 3

    assert len(result["messages"]) == 1
    assert isinstance(result["messages"][0], ToolMessage)

    tool_data = json.loads(result["messages"][0].content)
    assert tool_data["success"] is True
    assert len(tool_data["search_queries"]) == 3

    # Exact match
    assert len(result["relevant_jobs"]) == 1
    assert result["relevant_jobs"][0]["title"] == "Software Engineer"

    # Related role is preserved separately
    assert len(result["uncertain_jobs"]) == 1
    assert result["uncertain_jobs"][0]["title"] == "Python Developer"

    assert result["excluded_jobs"] == []

    assert result["relevance_summary"] == {
        "total": 2,
        "relevant": 1,
        "uncertain": 1,
        "excluded": 0
    }


def test_tool_failure():

    fake_result = {
        "success": False,
        "total_jobs_found": 0,
        "retrieved_jobs": 0,
        "job_listings": [],
        "error": "Adzuna temporarily unavailable"
    }

    state = make_state("test_call_2")

    with patch("app.agent.search_jobs_tool") as mock_tool:
        mock_tool.invoke.return_value = fake_result

        result = execute_tools_node(state)

    assert result["job_listings"] == []
    assert result["total_jobs_found"] == 0
    assert result["tool_call_count"] == 1
    assert result["search_attempts"] == 1

    assert len(result["messages"]) == 1

    tool_data = json.loads(result["messages"][0].content)

    assert tool_data["success"] is False
    assert "Adzuna temporarily unavailable" in tool_data["error"]

    assert result["relevant_jobs"] == []
    assert result["uncertain_jobs"] == []
    assert result["excluded_jobs"] == []

    assert result["relevance_summary"] == {
        "total": 0,
        "relevant": 0,
        "uncertain": 0,
        "excluded": 0
    }

    mock_tool.invoke.assert_called_once()


def test_search_stops_when_enough_relevant_jobs_are_found():

    jobs = [
        {
            "title": "Software Engineer",
            "company": f"Company {i}",
            "location": "Bangalore",
            "description": "Software engineering and development",
            "url": f"https://example.com/stop{i}"
        }
        for i in range(5)
    ]

    fake_result = {
        "success": True,
        "total_jobs_found": 100,
        "retrieved_jobs": 5,
        "job_listings": jobs,
        "error": None
    }

    with patch("app.agent.search_jobs_tool") as mock_tool:
        mock_tool.invoke.return_value = fake_result

        result = execute_tools_node(make_state())

    assert result["search_attempts"] == 1
    assert mock_tool.invoke.call_count == 1
    assert len(result["relevant_jobs"]) == 5


def test_search_deduplicates_jobs_across_queries():

    first_result = {
        "success": True,
        "total_jobs_found": 100,
        "retrieved_jobs": 3,
        "job_listings": [
            {
                "title": "Software Engineer",
                "company": f"Company {i}",
                "location": "Bangalore",
                "description": "Software engineering",
                "url": f"https://example.com/dedup{i}"
            }
            for i in range(3)
        ],
        "error": None
    }

    second_result = {
        "success": True,
        "total_jobs_found": 120,
        "retrieved_jobs": 3,
        "job_listings": [
            {
                "title": "Software Engineer",
                "company": "Company 0",
                "location": "Bangalore",
                "description": "Software engineering",
                "url": "https://example.com/dedup0"
            },
            {
                "title": "Software Engineer",
                "company": "Company 3",
                "location": "Bangalore",
                "description": "Software engineering",
                "url": "https://example.com/dedup3"
            },
            {
                "title": "Software Engineer",
                "company": "Company 4",
                "location": "Bangalore",
                "description": "Software engineering",
                "url": "https://example.com/dedup4"
            }
        ],
        "error": None
    }

    with patch("app.agent.search_jobs_tool") as mock_tool:
        mock_tool.invoke.side_effect = [
            first_result,
            second_result
        ]

        result = execute_tools_node(make_state())

    assert result["search_attempts"] == 2
    assert mock_tool.invoke.call_count == 2
    assert len(result["job_listings"]) == 5
    assert len(result["relevant_jobs"]) == 5
