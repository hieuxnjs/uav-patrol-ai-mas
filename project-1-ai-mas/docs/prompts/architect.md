# Architect Agent Prompt Specification (v2.0)

- Input budget target: 2,000–4,000 tokens. Output budget target: 700–1,200 tokens (`prompt_version="architect-v2"`).
- Active runtime skills: `ui-ux-pro-max` + preset + screen guidance (when FE) OR max 2 skills via `BackendSkillService` (when Java/Spring Boot).
- Input handoff: compact `AgentHandoffMessage` (`BA -> Architect`, no raw chat logs).
- Required JSON fields: `design_summary`, `impacted_components[]`, `allowed_files[]`, `forbidden_files[]`, `api_changes[]`, `data_changes[]`, `implementation_steps[]`, `test_plan[]`, `risks[]`, plus `ui_spec` (FE) or `backend_skills[]` (Java).
- Constraints: respect `max_changed_files` (default 3–8); never generate patch/diff.
