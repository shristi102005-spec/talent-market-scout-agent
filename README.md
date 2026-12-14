# Talent Market Scout Agent

An AI-powered, human-in-the-loop talent market research agent built with **LangGraph, LangChain, Google Gemini, and the Adzuna Jobs API**.

The agent accepts a job role and location, identifies ambiguous inputs, searches real job postings, analyzes hiring-market evidence, and generates a structured market report.

## Key Features

- **Human-in-the-loop clarification:** Detects missing or ambiguous inputs and pauses for user clarification.
- **Agent-driven job search:** Uses a Gemini model with a bound LangChain job-search tool.
- **Real job data:** Retrieves job postings through the Adzuna Jobs API.
- **Search broadening:** Uses role variants and bounded search attempts to improve relevant-result coverage.
- **Deduplication:** Removes duplicate postings across search queries.
- **Relevance classification:** Separates relevant, uncertain, and excluded postings.
- **Market analysis:** Analyzes skill demand, employer activity, posting recency, and compensation.
- **Structured reporting:** Uses Pydantic schemas for a validated market report.
- **Batch processing:** Supports skill analysis in batches of up to 200 postings.
- **Bounded execution:** Limits tool calls, search attempts, pagination, and API retries.
- **Evidence-based reporting:** Includes confidence levels, supporting posting counts, assumptions, and limitations.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Agent orchestration | LangGraph |
| LLM framework | LangChain |
| Language model | Google Gemini 2.5 Flash |
| Job data | Adzuna Jobs API |
| Structured output | Pydantic |
| HTTP requests | Requests |
| Configuration | python-dotenv |
| Testing | pytest |

## Architecture

```text
User Input
    |
    v
Input Validation
    |
    +---- Ambiguous / Missing ----> Human Clarification
    |                                      |
    |                                      v
    |                                Re-validation
    |                                      |
    +--------------------------------------+
    |
    v
Gemini Agent
    |
    v
LangChain Job Search Tool
    |
    v
Adzuna Jobs API
    |
    v
Search Results and Deduplication
    |
    v
Relevance Classification
    |
    v
Evidence-based Market Analysis
    |
    v
Pydantic Structured Report
    |
    v
Markdown Market Brief
```

## Project Structure

```text
talent-market-scout-agent/
|
|-- app/
|   |-- __init__.py
|   |-- agent.py
|   |-- graph.py
|   |-- job_search.py
|   |-- llm.py
|   |-- market_analysis.py
|   |-- nodes.py
|   |-- relevance.py
|   |-- report_generator.py
|   |-- schemas.py
|   |-- search_planner.py
|   |-- state.py
|   |-- tools.py
|
|-- tests/
|   |-- test_agent.py
|   |-- test_hitl.py
|   |-- test_job_search.py
|   |-- test_market_analysis.py
|   |-- test_nodes.py
|   |-- test_report_generator.py
|   |-- test_search_planner.py
|
|-- samples/
|   |-- clear_data_analyst_bangalore.txt
|   |-- ambiguous_engineer_texas.txt
|   |-- sample-data-analyst-bangalore.json
|   |-- sample-data-analyst-bangalore.md
|   |-- sample-engineer-texas.json
|   |-- sample-engineer-texas.md
|
|-- main.py
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- README.md
```

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/shristi102005-spec/talent-market-scout-agent.git
cd talent-market-scout-agent
```

### 2. Create a virtual environment

Windows:

```powershell
python -m venv venv
venv\Scripts\activate
```

macOS/Linux:

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

```env
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
GOOGLE_API_KEY=your_google_api_key
```

Obtain API credentials from:

- Adzuna Developer API: https://developer.adzuna.com/
- Google AI Studio: https://aistudio.google.com/

Never commit your actual `.env` file or API credentials.

## Running the Agent

Start the interactive CLI:

```bash
python main.py
```

The application provides two sample inputs.

### Sample 1: Clear Input

```text
Role: Data Analyst
Location: Bangalore
```

The agent validates the input and proceeds to job search and market analysis.

### Sample 2: Ambiguous Input

```text
Role: Engineer
Location: Texas
```

The agent detects that "Engineer" is too broad and asks the user to specify a specialization before continuing.

For the demonstrated run, the clarification response was:

```text
Software Engineer
```

The graph resumes execution with the clarified role.

## Sample Run Results

Two end-to-end sample executions were completed using real Adzuna job-search results.

| Metric | Data Analyst / Bangalore | Software Engineer / Texas |
|---|---:|---:|
| Initial role | Data Analyst | Engineer |
| Final role | Data Analyst | Software Engineer |
| Clarification required | No | Yes |
| Total matching jobs | 639 | 9,270 |
| Retrieved postings | 10 | 10 |
| Relevant postings | 10 | 10 |
| Uncertain postings | 0 | 0 |
| Excluded postings | 0 | 0 |
| Pay disclosure | 40% | 100% |
| Hiring outlook | Competitive | Competitive |

These are observed results from the sample executions, not permanent market statistics.

Full terminal transcripts:

- `samples/clear_data_analyst_bangalore.txt`
- `samples/ambiguous_engineer_texas.txt`

### Interpreting the Results

The total matching-job count represents the source-reported search count, not the number of postings analyzed.

Both demonstrations analyzed 10 retrieved postings. Therefore, the reported skills, employers, compensation, and recency statistics describe the retrieved sample only.

The ambiguous-input run demonstrates the clarification and resume workflow. Broad search results can still contain imperfectly relevant job titles, so recommendations should be interpreted alongside the relevance and sample-size limitations.

## Market Report

The structured report can include:

- Executive summary
- Total matching jobs and retrieved postings
- Relevant, uncertain, and excluded postings
- In-demand skills and posting counts
- Market insights with confidence levels
- Top employers
- Compensation statistics, where reliable salary data is available
- Posting recency analysis
- Job title and skill recommendations
- Hiring outlook: Favourable, Competitive, or Hard to fill
- Run notes, clarification history, search history, and limitations

Compensation statistics are not combined across different currencies. Salary periods are reported as unspecified when the source does not provide a reliable period.

## Human-in-the-Loop Workflow

The graph uses LangGraph's `interrupt()` mechanism to pause execution when clarification is required.

The CLI collects the user's answer and resumes the graph using:

```python
Command(resume=answer)
```

A `MemorySaver` checkpointer maintains graph state for the active execution thread. This implementation uses in-memory checkpointing rather than persistent database storage.

## Testing

Run the complete test suite:

```bash
python -m pytest -v
```

The test suite covers:

- Agent and tool execution
- Human-in-the-loop interruption and resume
- Job search pagination and deduplication
- Search planning
- Skill normalization and batch processing
- Compensation analysis
- Posting date and recency analysis
- Structured report generation
- Fallback report generation

Latest verified result: **32 tests passed, 1 warning**.

The warning concerns Gemini's fixed sampling defaults and is non-fatal.

## Design Considerations

- Search attempts and tool calls are bounded to prevent uncontrolled agent execution.
- API retries use exponential backoff for temporary failures.
- Pagination is capped at 15 pages, with a maximum of 20 postings per page.
- Duplicate postings are removed before analysis.
- Skill demand counts each normalized skill at most once per posting.
- Missing, invalid, and mixed-currency salary data are handled cautiously.
- The report is grounded in retrieved evidence rather than invented market statistics.
- Small samples are explicitly identified and are not extrapolated to the entire market.

## Limitations

- Job coverage depends on the Adzuna API's available listings and geographic coverage.
- API rate limits, outages, and network failures can affect retrieval.
- Search results are a snapshot and may change over time.
- Search relevance is not perfect; broad role variants can introduce less relevant listings.
- Salary statistics are limited by the completeness and consistency of source data.
- Salary periods may be unavailable in source listings.
- Small retrieved samples may not represent the full hiring market.
- The current checkpoint saver stores state in memory and does not provide durable persistence across process restarts.

## Future Improvements

- Persistent checkpoint storage using a database-backed checkpointer.
- Additional job-source integrations.
- More advanced relevance scoring and ranking.
- Persistent run history and report export.
- Improved geographic and salary-period normalization.

---

**Built as an AI Enablement technical assessment project.**