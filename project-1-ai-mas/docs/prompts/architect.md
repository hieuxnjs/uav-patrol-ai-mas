# Architect Agent Prompt Specification (v1.0)

- Input budget target: 2,000–4,000 tokens. Output budget target: 700–1,200 tokens.
- Required JSON fields: `design_summary`, `impacted_components[]`, `allowed_files[]`, `forbidden_files[]`, `api_changes[]`, `data_changes[]`, `implementation_steps[]`, `test_plan[]`, `risks[]`.
- Constraints: respect `max_changed_files` (default 3–8); never generate patch/diff.
