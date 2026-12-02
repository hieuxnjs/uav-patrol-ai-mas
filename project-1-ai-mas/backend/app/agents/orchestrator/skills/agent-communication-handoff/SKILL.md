---
name: agent-communication-handoff
description: Typed Pydantic/JSON artifact handoffs, correlation tracking, and safe token-reduction rules (distilled from 567-labs/instructor, MatiasIac/SACP, microsoft/LLMLingua).
source_repos: [567-labs/instructor, pydantic/pydantic, MatiasIac/SACP, microsoft/LLMLingua]
layer: communication
version: "1.0"
---

# Agent Communication & Handoff — Compact Skill

## 1. Standardized `TASK_HANDOFF` Envelope
Never pass prose summaries or full chat history between agents. Exchange `AgentHandoffMessage`:
- `task_id`, `correlation_id`, `sender`, `recipient`, `message_type="TASK_HANDOFF"`, `status`
- `payload`: `{artifact_type, artifact_id, artifact_version, summary, requirement_ids|components|allowed_files|bugs, api_contract}`
- `constraints`: Explicit non-negotiable guardrails (`must_follow_requirements`, `do_not_invent_missing_requirements`, `follow_architecture`, `do_not_modify_api_contract_without_approval`).

## 2. Structured Validation (Instructor Pattern)
- Validate every LLM response against Pydantic schema (`BaseAgent.invoke_structured`).
- Allow at most **1** `SchemaRepair` retry with exact validation error (`<= 400` chars); fail closed on second invalid JSON.

## 3. Token Reduction vs Safety Rule (LLMLingua Warning)
1. **Deduplicate & Slice First**: Strip `node_modules/`, `dist/`, raw chat logs, and unchanged file sections before considering compression.
2. **NEVER Lossy-Compress Critical Tokens**: Never abbreviate or compress JSON Schemas, API contracts, git diff hunks, variable/class names, error codes, `FR/US/AC/TASK` IDs, or `Acceptance Criteria`.
