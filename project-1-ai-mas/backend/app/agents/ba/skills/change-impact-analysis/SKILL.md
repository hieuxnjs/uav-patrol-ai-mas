---
name: change-impact-analysis
description: Analyze downstream impact across requirements, APIs, DB metadata, UI, and tests when scope changes (distilled from edhahn/agent-skills & agent-skills-public).
source_repos: [edhahn/agent-skills, kari-ai-lab/agent-skills-public]
priority: P1
version: "1.0"
---

# Change Impact Analysis — BA Compact Skill

## 1. Impact Assessment Checklist
When a user modifies an existing requirement or AI Model contract:
1. **Requirements**: Which `FR-xxx`, `NFR-xxx`, `US-xx`, `AC-xx` are added, modified, or invalidated?
2. **Cross-Service Boundaries**: Does the change affect `Spring Boot Backend`, `React Dashboard`, `Vision Worker / AI Model 1 & 2 contracts`, or `MySQL` metadata?
3. **Concurrency & Performance Risk**: Does the change introduce concurrent updates, list queries (N+1), or binary media flow? Flag risk for `Architect` & `Tester`.
4. **Regression Scope**: List existing `UC-xx` / `AC-xx` that `TesterAgent` must re-verify.

## 2. Output Rule
Emit concise `assumptions[]` + updated `acceptance_criteria[]` + `out_of_scope[]` so `ArchitectAgent` bounds `allowed_files` safely without breaking existing contracts.
