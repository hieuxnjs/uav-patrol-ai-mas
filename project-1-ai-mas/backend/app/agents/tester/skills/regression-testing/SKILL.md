---
name: regression-testing
description: Post-fix verification, full-suite safety checks, and flaky test detection (distilled from Nitpathak/QA-test-automation-skills-agents and YevheniiaQA/qa-agent-toolkit).
source_repos: [Nitpathak/QA-test-automation-skills-agents, YevheniiaQA/qa-agent-toolkit]
phase: 3
version: "1.0"
---

# Regression Testing — Tester Compact Skill

## 1. Post-Repair Verification Protocol
After Developer Agent submits a repair patch (`repair_attempt >= 1`):
1. **Verify Targeted Bug Fix**: Re-run the exact failing test(s) that triggered the bug report.
2. **Verify Blast Radius (Full Suite)**: Run the full test command (`mvn test`, `pytest`, or `npm run build && playwright test`) — **never** declare `PASS` from a single filtered test alone!
3. **Before vs After Comparison**: Confirm `passed` count did not drop and no existing test was deleted, `@Disabled`, or `.skip()`ped.

## 2. Flaky Test Guard
- If a test passes intermittently or depends on wall-clock timing (`Thread.sleep`), flag `FLAKY_TEST` in `bug-analysis` instead of ignoring it.
- Verify database cleanup (`@Transactional` rollback or isolated schema/Testcontainers) so tests remain order-independent.
- Escalate `ABORT_ENVIRONMENT` if failure stems from missing Docker daemon/image rather than code regression.
