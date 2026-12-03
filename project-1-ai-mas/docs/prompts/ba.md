# BA Agent Prompt Specification (v2.0)

- Input budget target: 1,500–3,000 tokens. Output budget target: 500–900 tokens (`prompt_version="ba-v2"`).
- Active runtime skills (`BASkillService`, max 2/call): `backend/app/agents/ba/skills/*/SKILL.md` + `prompts/{system,analysis}.md`.
- Required JSON fields: `status` (`READY_FOR_ARCHITECT|NEEDS_CLARIFICATION`), `summary`, `user_stories[]`, `acceptance_criteria[]`, `assumptions[]`, `open_questions[]`, `out_of_scope[]`, `missing_information[]` (+ optional `functional_requirements[]`, `non_functional_requirements[]`, `use_cases[]`, `backlog_items[]`).
- Forbidden: designing classes/DB schemas/broker choices or editing code; guessing missing critical business rules.
