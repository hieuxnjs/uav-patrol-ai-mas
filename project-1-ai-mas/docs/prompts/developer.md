# Developer Agent Prompt Specification (v2.0)

- Input budget target: 3,000–6,000 tokens (1,500–3,500 in repair mode). Output budget target: 500–1,500 tokens (up to `developer_fe_max_output_tokens=2400` for FE React diffs; `prompt_version="developer-v2"`).
- Active runtime skills: `frontend-design` + `tailwind-design-system` + screen layout guide (FE), OR max 2 skills via `BackendSkillService` (Java); Repair mode loads `web-design-reviewer` (FE) or testing/domain skills (Java).
- Input handoff: `AgentHandoffMessage` (`ARCHITECT -> DEVELOPER`, or `TESTER -> DEVELOPER` `REPAIR_REQUEST` with `bugs[]`).
- Required JSON fields: `patch` (unified diff), `changed_files[]`, `summary`, `assumptions[]`, `commands_to_test[]`.
- Constraints: only touch `allowed_files`; never edit `.env`, secrets, alter API contracts without approval, or disable failing assertions.
