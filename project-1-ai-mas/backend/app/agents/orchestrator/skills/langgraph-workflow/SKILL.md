---
name: langgraph-workflow
description: Central LangGraph state machine, deterministic + LLM node separation, bounded retry, and human-in-the-loop interrupts (distilled from langchain-ai/langgraph & FoundationAgents/MetaGPT).
source_repos: [langchain-ai/langgraph, langgraph-supervisor-py, FoundationAgents/MetaGPT, byte-ish/langgraph-agent-orchestration]
layer: orchestration
version: "1.0"
---

# LangGraph Workflow — Orchestrator Skill

## 1. Supervisor Topology (MetaGPT Roles on LangGraph)
Use one central `StateGraph(TaskGraphState)` where deterministic nodes guard every LLM node:
- `validate_input` (deterministic) -> `run_ba` (LLM) -> `wait_user_ba` (`interrupt`)
- `run_architect` (LLM + workspace scan) -> `wait_arch_approval` (`interrupt`)
- `run_developer` (LLM + `PatchService` scope guard) -> `run_qa` (Docker sandbox first; LLM only on fail)
- `run_repair` (bounded `repair_count < 3`) -> `human_approval` (`interrupt`) -> `deploy_demo` (`/health` + rollback)

## 2. State, Checkpointing & Retry Policies
- **Typed State**: Store compact `artifact_id` / JSON summaries in `TaskGraphState`, never raw multi-turn chat logs.
- **Deterministic Routing**: Use pure conditional edge functions (`routing.py`) for `status`, `repair_count`, `environment_error`, and `approval_status`.
- **Fail-Closed Gates**: `environment_error` halts without burning repair attempts; missing human approval blocks `deploy_demo`.
- **Parallelism Scope**: Parallelize only independent read/eval tasks (e.g., offline Promptfoo cases), never concurrent writes to the same git workspace.
