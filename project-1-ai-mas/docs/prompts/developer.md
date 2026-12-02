# Developer Agent Prompt Specification (v1.0)

- Input budget target: 3,000–6,000 tokens (1,500–3,500 in repair mode). Output budget target: 500–1,500 tokens.
- Required JSON fields: `patch` (unified diff), `changed_files[]`, `summary`, `assumptions[]`, `commands_to_test[]`.
- Constraints: only touch `allowed_files`; never edit `.env`, secrets, or disable failing assertions.
