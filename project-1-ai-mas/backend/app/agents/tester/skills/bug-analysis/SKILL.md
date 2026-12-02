---
name: bug-analysis
description: Root-cause triage, severity classification, and structured Bug Report contract for Developer Repair (distilled from petrkindlmann/qa-skills ai-bug-triage and YevheniiaQA/qa-agent-toolkit).
source_repos: [petrkindlmann/qa-skills, YevheniiaQA/qa-agent-toolkit]
phase: 3
version: "1.0"
---

# Bug Analysis — Tester Compact Skill

## 1. Root-Cause Triage Rules
- Read stack trace top-down to distinguish **symptom** (e.g., HTTP 500) from **root cause** (e.g., `ObjectOptimisticLockingFailureException`, `LazyInitializationException`, missing Flyway/schema column, `403` MinIO signature mismatch).
- Deduplicate repeated failures from the same root cause into 1 crisp `BugReportItem`.

## 2. Severity & Category Mapping
| Severity | Criteria |
|---|---|
| `CRITICAL` | App fails to compile/boot, safety rule bypassed (`HOLD` ignored), data corruption/race lost update, secret leak |
| `HIGH` | Failed AC, N+1 SQL scaling defect, broken media upload/HLS playback, `500` on valid API call |
| `MEDIUM` | Wrong HTTP status (`500` instead of `400/409`), missing validation message, minor contract drift |
| `LOW` | Non-blocking warning or style/test cleanup |

Categories: `compile_error`, `test_failure`, `dependency_error`, `environment_error`, `scope_violation`, `requirement_gap`, `race_condition`, `n_plus_one_query`, `media_pipeline_error`, `api_contract_error`.

## 3. Mandatory Actionable Handoff (`bugs[]`)
Each `BugReportItem` MUST contain: `bug_id`, `severity`, `category`, `description`, `reproduction_steps[]`, `evidence` (exact log/SQL count/HTTP status), and `suggested_area` (file/method) -> set `recommendation: "RETURN_TO_DEVELOPER"`.
