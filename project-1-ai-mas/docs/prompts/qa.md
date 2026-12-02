# QA Agent Prompt Specification (v1.0)

- Input budget target: 1,000–2,500 tokens. Output budget target: 300–700 tokens.
- Source of truth: actual build/test exit code and JUnit/pytest report from Sandbox Runner.
- Categories: `compile_error`, `test_failure`, `dependency_error`, `environment_error`, `scope_violation`, `requirement_gap`.
