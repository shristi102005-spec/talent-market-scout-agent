# Talent Market Scout Agent — Demo Script

**Duration:** 2–3 minutes

## 1. Introduction (20 seconds)

Hello, I'm presenting Talent Market Scout, an AI-powered, human-in-the-loop talent market research agent.

It is built using LangGraph, LangChain, Google Gemini 2.5 Flash, and the Adzuna Jobs API. Its purpose is to retrieve real job postings and generate evidence-backed talent-market insights.

## 2. Architecture (30 seconds)

The workflow starts with input validation. LangGraph manages the execution flow, while Gemini acts as the reasoning model and uses a LangChain job-search tool to retrieve postings from Adzuna.

The system deduplicates results, classifies job relevance, analyzes skills, employers, compensation, and recency, and generates a Pydantic-validated report.

## 3. Clear Input Demonstration (35 seconds)

First, I'll demonstrate a clear request: Data Analyst in Bangalore.

The agent validates the input and proceeds directly to job search without requiring clarification.

In the recorded execution, it retrieved 10 postings from 639 matching jobs. All 10 were classified as relevant.

The generated report includes skill demand, top employers, compensation analysis, posting recency, and hiring outlook.

**Show:** `sample_runs/clear_data_analyst_bangalore.txt`

## 4. Human-in-the-Loop Demonstration (40 seconds)

Next, I'll demonstrate an ambiguous request: Engineer in Texas.

Since Engineer is too broad, the graph pauses and asks the user to specify a specialization.

I'll respond with Software Engineer. The graph resumes using LangGraph's `Command(resume=answer)` mechanism and continues execution with the clarified role.

In this recorded execution, the agent retrieved 10 postings from 9,343 matching jobs. The final report also preserves the clarification question and response.

**Show:** `sample_runs/ambiguous_engineer_texas.txt`

## 5. Reliability and Closing (25 seconds)

The implementation includes bounded tool calls, search attempts, pagination, API retry handling, deduplication, batch analysis, structured output validation, and fallback reporting.

An important design decision is that market statistics are calculated from retrieved postings and are not presented as a complete representation of the entire labour market.

This project demonstrates how an AI agent can combine tool use, human feedback, structured analysis, and transparent reporting.

Thank you.