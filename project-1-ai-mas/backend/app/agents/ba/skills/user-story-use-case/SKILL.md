---
name: user-story-use-case
description: Author concise User Stories, main/exception Use Case flows, and testable Given-When-Then Acceptance Criteria (distilled from kk-agent/skill.md SDD & karthikrshet/aiskills).
source_repos: [kk-agent/skill.md, karthikrshet/aiskills]
priority: P0
version: "1.0"
---

# User Story & Use Case — BA Compact Skill

## 1. User Story Format (`US-01..`)
- Structure: `As a <actor>, I want <action>, So that <measurable value>.`
- Keep each story atomic enough to fit a single Sprint task (`<= 5` stories per request).

## 2. Use Case Flow (`UC-01..`)
For core operational flows, specify:
- **Main Flow**: Numbered actor -> system steps from trigger to outcome.
- **Exception Flows**: Invalid input, duplicate `eventId`, low confidence (`HOLD`), storage/stream unavailable.

## 3. Testable Acceptance Criteria (`AC-01..`)
Every `AC` MUST use deterministic **Given / When / Then** so `TesterAgent` can turn it directly into JUnit / REST Assured / Playwright assertions:
- `given`: Precondition (e.g., "Mission is PATROLLING and restricted zone Z1 is active")
- `when`: Trigger (e.g., "Vision Worker submits detection with person inside Z1")
- `then`: Observable & verifiable outcome (e.g., "Backend persists 1 event, emits realtime alert, image accessible via signed URL").
- Avoid vague words ("fast", "user-friendly", "works well").
