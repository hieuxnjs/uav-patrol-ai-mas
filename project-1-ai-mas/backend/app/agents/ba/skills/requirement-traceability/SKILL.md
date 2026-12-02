---
name: requirement-traceability
description: Link FR/NFR IDs to User Stories, Use Cases, API/Code tasks, and Test Cases (distilled from kk-agent/skill.md & agent-skills-public).
source_repos: [kk-agent/skill.md, kari-ai-lab/agent-skills-public]
priority: P1
version: "1.0"
---

# Requirement Traceability — BA Compact Skill

## 1. Traceability Matrix Contract
Maintain end-to-end links across MAS artifacts using shared IDs:
`FR-xxx / NFR-xxx -> US-xx -> UC-xx -> TASK-xxx -> TC-xxx (AC-xx)`

| Field | Owner Agent | Purpose |
|---|---|---|
| `requirementId` (`FR-001`, `NFR-001`) | BA | Business / quality invariant |
| `storyId` (`US-01`), `useCaseId` (`UC-01`) | BA | Operational flow & value |
| `taskId` (`TASK-001`), `allowed_files` | BA / Architect | Bounded implementation scope |
| `testCaseId` (`TC-001`, `AC-01`) | Tester | Proof of pass / failure attribution |

## 2. Orphan Prevention
- Every `US-xx` and `AC-xx` must trace back to at least one `FR-xxx` or `NFR-xxx`.
- When `TesterAgent` reports `TC-001` failed, map failure directly to the impacted `US-xx` / `AC-xx` in `uncovered_criteria`.
