---
name: requirement-elicitation
description: Structured discovery and targeted clarification questions to eliminate ambiguity before design (distilled from karthikrshet/aiskills requirement-clarification & grill-me).
source_repos: [karthikrshet/aiskills, kk-agent/skill.md]
priority: P0
version: "1.0"
---

# Requirement Elicitation — BA Compact Skill

## 1. Ambiguity Scan (UAV Patrol + MAS)
Check the incoming request against 5 dimensions before finalizing spec:
1. **Actors & Triggers**: Who initiates action (Operator, Admin, Vision Worker, System scheduler)?
2. **Domain Rules & Thresholds**: Exact confidence threshold, geofence violation rule, battery low %, or `HOLD` fallback?
3. **Data & Media Boundaries**: Image vs video source, retention/audit rule, pagination bounds?
4. **Error & Offline Behavior**: What happens when Vision AI fails, WebSocket drops, or duplicate `eventId` arrives?
5. **Scope Boundaries**: Explicitly list `out_of_scope` (e.g., no physical drone hardware/PX4 in MVP unless requested).

## 2. Clarification Protocol
- Ask **at most 3–5** high-impact, non-trivial questions in `open_questions[]` (only if missing info blocks Architect/Tester).
- If blocking questions exist, set `status: "NEEDS_CLARIFICATION"`; never silently invent critical business rules.
- When `clarifications` are provided, resolve the questions, record explicit `assumptions[]` if minor, and promote to `READY_FOR_ARCHITECT`.
