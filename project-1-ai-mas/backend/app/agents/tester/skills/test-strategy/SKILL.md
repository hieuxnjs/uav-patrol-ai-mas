---
name: test-strategy
description: Risk-based test planning and requirement-to-test traceability (distilled from petrkindlmann/qa-skills, YevheniiaQA/qa-agent-toolkit, Nitpathak/QA-test-automation-skills-agents).
source_repos: [petrkindlmann/qa-skills, YevheniiaQA/qa-agent-toolkit, Nitpathak/QA-test-automation-skills-agents]
phase: 1
version: "1.0"
---

# Test Strategy — Tester Compact Skill

## 1. Requirement-to-Test Traceability
Map every `AC-xx` in `ba_artifact.acceptance_criteria` and `architecture_artifact.test_plan` to at least 1 executable verification case:
- **Happy Path**: Valid input -> expected state transition & persisted row.
- **Boundary & Negative**: Invalid coordinates, negative altitude, confidence `< threshold` (must transition UAV to `HOLD`), unauthorized/invalid state transition (`409 Conflict`).
- **UAV Domain Risk Gate**: Before marking a feature ready, verify whether it touches: (a) concurrent updates/workers, (b) list/dashboard queries, or (c) image/video MinIO flow.

## 2. Test Pyramid Allocation
| Layer | Target Share | Purpose in UAV Patrol |
|---|---|---|
| Unit / Slice (`JUnit 5`, `@WebMvcTest`, `@DataJpaTest`) | 70% | State machine, geofence polygon check, DTO validation, query count |
| Integration (`Testcontainers` / `REST Assured` / `Schemathesis`) | 20% | MySQL/Redis/MinIO wiring, OpenAPI contract, race condition reproduction |
| Load & E2E (`k6`, `Playwright`) | 10% | p95 latency under concurrent detections, Dashboard critical paths |

## 3. Exit Criteria (Quality Gate)
- 100% mapped `AC-xx` covered; 0 failing tests; 0 ignored/disabled assertions.
- Never approve a patch that deletes or relaxes an assertion just to pass CI.
