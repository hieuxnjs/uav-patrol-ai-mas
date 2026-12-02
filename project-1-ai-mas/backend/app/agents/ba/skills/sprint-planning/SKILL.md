---
name: sprint-planning
description: Define Sprint Goal, bounded Sprint Backlog, priority order, and Definition of Done (distilled from DYAI2025/gpt-sw-dev-skills & agent-engineering-handbook).
source_repos: [DYAI2025/gpt-sw-dev-skills, d-padmanabhan/agent-engineering-handbook]
priority: P1
version: "1.0"
---

# Sprint Planning — BA Compact Skill

## 1. Sprint Definition Rules (Project 2 UAV Patrol)
- **Sprint Goal**: 1 clear demoable increment (e.g., *"Sprint 1: Vision detection -> Spring Boot geofence rule -> MySQL event persistence"*).
- **Sprint Scope**: Select only highest-priority `P0` stories that satisfy dependencies (`Vision -> Backend -> Dashboard` before `PX4/Gazebo`).
- **Priority Cut Order**: If capacity/budget is tight, defer `P1/P2` enhancements (`PX4/Gazebo`, `Android`, extra charts) while protecting core safety & patrol flows.

## 2. Definition of Done (DoD)
A Sprint item is Done ONLY when:
1. `BA` spec confirmed (`READY_FOR_ARCHITECT`).
2. `Architect` plan approved (`allowed_files` bounded).
3. `Developer` patch applied cleanly.
4. `Tester` sandbox tests + build pass (`PROCEED_TO_REVIEW`).
5. Human reviewer approves before deploy + `/health` passes.
