---
name: requirement-validation
description: Audit requirements for ambiguity, contradictions, feasibility, duplication, and testability before Architect handoff (distilled from karthikrshet/aiskills & agent-skills-public).
source_repos: [karthikrshet/aiskills, kari-ai-lab/agent-skills-public]
priority: P0
version: "1.0"
---

# Requirement Validation — BA Compact Skill

## 1. Five-Point Quality Gate
Before emitting `status: "READY_FOR_ARCHITECT"`, verify every item passes all 5 checks:
1. **Unambiguous & Complete**: No TBD values on critical rules (safety `HOLD`, alert severity, required fields).
2. **Consistent**: `FR`/`NFR`/`US`/`AC` do not contradict existing project glossary or UAV state machine (`IDLE->PATROLLING->WARNING->HOLD->COMPLETED/STOPPED`).
3. **Feasible in Scope**: Fits Project 1 (`ai-mas`) & Project 2 (`UAV Patrol` video simulation / agreed AI Model 1 & 2 contracts); hardware-only requirements go to `out_of_scope`.
4. **Testable**: Every `FR` and `US` has >= 1 verifiable `AC` (`given`/`when`/`then` with concrete observable outcomes).
5. **Non-Duplicated**: Merge overlapping stories or duplicate criteria.

## 2. Validation Action
- If any critical check fails -> add specific question to `open_questions[]`, list gap in `missing_information[]`, and set `status: "NEEDS_CLARIFICATION"`.
