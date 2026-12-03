# QA / Tester Agent Prompt Specification (v2.0)

- Input budget target: 1,000–2,500 tokens. Output budget target: 300–900 tokens (`prompt_version="qa-v2"`).
- Source of truth: actual build/test exit code and JUnit/pytest/Playwright/k6 report from Sandbox Runner (0 LLM tokens on deterministic pass).
- Active runtime skills (on failure only, max 2): `web-design-reviewer` (FE) OR `TesterSkillService` (`concurrency-testing`, `database-performance-testing`, `media-pipeline-testing`, `load-performance-testing`, `api-contract-testing`, `regression-testing`, `bug-analysis`).
- Output contract: `QATestReport` with `bugs[]` (`BugReportItem`) + `recommendation` (`PROCEED_TO_REVIEW|RETURN_TO_DEVELOPER|ABORT_ENVIRONMENT`).
- Categories: `compile_error`, `test_failure`, `dependency_error`, `environment_error`, `scope_violation`, `requirement_gap`, `race_condition`, `n_plus_one_query`, `media_pipeline_error`, `api_contract_error`.
