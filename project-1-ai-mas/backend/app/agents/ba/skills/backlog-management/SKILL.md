---
name: backlog-management
description: Decompose specifications into prioritized Epics, User Stories, and bounded Tasks with dependencies (distilled from karthikrshet/aiskills task-decomposition, kk-agent/skill.md, microsoft/skills).
source_repos: [karthikrshet/aiskills, kk-agent/skill.md, microsoft/skills]
priority: P0
version: "1.0"
---

# Backlog Management — BA Compact Skill

## 1. Hierarchy & Sizing Rules
Break large requests into Scrum artifacts (`EPIC-001` -> `US-01` -> `TASK-001`):
- Each `TASK-xxx` MUST be small enough for `DeveloperAgent` to implement within `max_changed_files` (<= 5 files) in one MAS run.
- Order `backlog_items[]` by **priority** (`P0`, `P1`, `P2`) and explicit **`depends_on`** IDs.

## 2. UAV Patrol Splitting Pattern
Never bundle Backend API + Media Pipeline + Frontend Dashboard into one giant task:
- **Backend Task**: State/API/Rule + JUnit test (`TASK-001`).
- **Media/Worker Task**: Object storage metadata + presigned flow (`TASK-002`, `depends_on: [TASK-001]`).
- **Frontend Task**: Dashboard view wired to Backend REST/WS (`TASK-003`, `depends_on: [TASK-001]`).
