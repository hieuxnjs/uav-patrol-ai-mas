---
name: requirement-analysis
description: Classify Functional/Non-Functional Requirements, Business Rules, Constraints, and Assumptions without leaking implementation choices (distilled from karthikrshet/aiskills & edhahn/agent-skills).
source_repos: [karthikrshet/aiskills, DYAI2025/gpt-sw-dev-skills, edhahn/agent-skills]
priority: P0
version: "1.0"
---

# Requirement Analysis — BA Compact Skill

## 1. Classification Rules (WHAT & WHY Only)
Split every requirement cleanly with unified IDs:
- **Functional (`FR-001..`)**: Observable system behaviors (e.g., ingest UAV video/detection, check restricted-zone polygon, persist event, notify Dashboard).
- **Non-Functional (`NFR-001..`)**: Quality & safety invariants:
  - *Idempotency*: Never duplicate detection/alert on repeated `eventId`.
  - *Performance*: Paginated list queries; no raw binary/Base64 media inside JSON payloads (store in object storage).
  - *Realtime & Audit*: Live status/alert updates + audit log on critical actions (`Start`, `Pause`, `RTH`, `Resolve`).
- **Business Rules & Constraints**: E.g., low confidence or missing telemetry transitions UAV to safe `HOLD` state; MAS never auto-deploys without Human Approval.

## 2. Separation Boundary
- Flag technical dependencies (e.g., "needs object storage" or "needs realtime channel") for `ArchitectAgent`, without dictating specific broker brands (Kafka vs RabbitMQ) or DB column types.
