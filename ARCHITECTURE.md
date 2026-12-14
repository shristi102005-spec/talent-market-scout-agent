# Talent Market Scout Agent — Architecture

## 1. Overview

Talent Market Scout is a human-in-the-loop market research agent built using LangGraph, LangChain, Google Gemini 2.5 Flash, and the Adzuna Jobs API. It accepts a job role and location, clarifies ambiguous inputs, retrieves real job postings, analyzes the available evidence, and produces a structured talent-market report.

## 2. System Components

| Component | Responsibility |
|---|---|
| `main.py` | Interactive CLI, initial state creation, and interrupt resumption |
| `state.py` | Typed shared state for graph execution |
| `nodes.py` | Input validation and ambiguity detection |
| `graph.py` | StateGraph construction, conditional routing, and checkpointing |
| `agent.py` | Gemini agent, tool-call handling, search orchestration, and execution limits |
| `tools.py` | LangChain tool interface for job search |
| `job_search.py` | Adzuna API requests, retries, pagination, normalization, and deduplication |
| `search_planner.py` | Role variants and bounded search planning |
| `relevance.py` | Relevant, uncertain, and excluded job classification |
| `market_analysis.py` | Skill demand, compensation, employers, recency, and batch analysis |
| `schemas.py` | Pydantic report models |
| `report_generator.py` | Evidence-grounded structured report and Markdown generation |

## 3. Execution Flow

1. **Input:** The CLI initializes the typed agent state with the requested role and location.
2. **Validation:** The graph checks for missing information and overly broad job titles.
3. **Human clarification:** When clarification is necessary, the graph pauses using LangGraph `interrupt()`. The CLI collects the response and resumes execution with `Command(resume=answer)`.
4. **Agent reasoning:** Gemini receives the user request and the bound job-search tool. The model determines whether to invoke the tool.
5. **Search planning:** Role variants are generated to improve relevant-result coverage. Search attempts and tool calls are bounded.
6. **Retrieval:** The LangChain tool calls the Adzuna API. The retrieval layer supports pagination, retries, and response normalization.
7. **Deduplication and relevance:** Duplicate postings are removed, then postings are classified as relevant, uncertain, or excluded.
8. **Analysis:** Relevant postings are analyzed for normalized skill demand, employer activity, compensation, and posting recency. Skill analysis supports batches of up to 200 postings.
9. **Reporting:** Pydantic structured output is generated and reconciled with deterministic evidence computed in Python. A Markdown market brief is produced. If structured LLM generation fails, a deterministic fallback report is used to preserve graceful degradation.

## 4. State and Control Flow

The graph uses an explicit `StateGraph(AgentState)` with conditional routing.

Main path:

`START → validate_input → agent → tools → agent → generate_report → END`

Clarification path:

`validate_input → clarify_input → validate_input`

The agent can route to a tool-limit node when its configured tool-call limit is reached. The graph uses a `MemorySaver` checkpointer and a thread ID to maintain state while the CLI handles interruptions.

## 5. Evidence and Reliability

- Search attempts, tool calls, page counts, and retries are bounded.
- Temporary API failures use retry handling with exponential backoff.
- Results from role variants are deduplicated before analysis.
- Skill variants are normalized, and a skill is counted at most once per posting.
- Compensation statistics are not combined across currencies.
- Missing or invalid salary values are excluded from salary calculations.
- Posting recency is calculated from available source dates.
- Structured reports are grounded in retrieved evidence; unsupported values should not be invented.
- Search history, clarification responses, assumptions, and limitations are retained in run notes.
- Deterministic Python calculations are used to reconcile factual statistics in the model-generated report.

## 6. Current Limitations

The system depends on Adzuna's coverage, API availability, and rate limits. Salary periods may be unspecified when the source does not provide them. The current `MemorySaver` implementation is in-memory and does not provide durable checkpoint persistence across process restarts. Market conclusions describe the retrieved sample rather than the entire labour market.

## 7. Testing

The project has a pytest suite covering agent execution, tool failures, human-in-the-loop resume, pagination, deduplication, search planning, market analysis, batching, and report generation.

Latest verified result: **32 tests passed, 1 non-fatal warning.**
