---
name: web-design-reviewer
description: Visual, UX, a11y, and runtime verification checklist for QA Agent & Repair (distilled from github/awesome-copilot web-design-reviewer).
source_repo: github/awesome-copilot (web-design-reviewer)
target_agents: [QA, Repair]
load_when: task_domain == "frontend" and (qa_failed or visual_check_requested)
est_tokens_formula: chars // 4 (body_only ~495, full ~556)
version: "1.0"
---

# Web Design Reviewer — QA & Repair Compact Skill

## 1. Review Loop (Deterministic First, LLM Only on Failure)
1. **Build/Type Gate**: Run `frontend_typecheck` (`tsc --noEmit`) & `frontend_build` (`vite build`) first.
2. **Browser Smoke (Playwright)**: Capture desktop (`1440x900`) + tablet (`1024x768`) screenshots, console errors, uncaught page errors, and failed API/WS calls.
3. **Audit Against Checklist**: Classify defects as `P0` (broken render/crash/unusable action), `P1` (layout overflow/missing state/low contrast), or `P2` (spacing/alignment polish).
4. **Repair**: Fix root cause ONLY inside `allowed_files`; re-run build + Playwright smoke.

## 2. UAV Patrol Visual & UX Checklist
| Check ID | Criterion | Fail Condition |
|---|---|---|
| `UI-01` | Layout Hierarchy | KPI cards >25% height or Video/Map hidden below fold on `1440x900` |
| `UI-02` | Overflow & Clipping | Horizontal scroll on desktop, overlapping text, truncated alert severity |
| `UI-03` | Dark Mode Contrast | Text/badge contrast `< 4.5:1` or unreadable map/video overlay labels |
| `UI-04` | Dual Status Encoding | Status shown by color dot alone without text (`ACTIVE`/`WARN`/`CRIT`/`OFFLINE`) |
| `UI-05` | Resilience States | Missing `loading`, `empty`, `error`, or `ws_disconnected` UI handling |
| `UI-06` | Safety Confirmation | Critical command (RTH/Abort/Resolve) executes without confirm dialog or feedback |
| `UI-07` | Runtime Hygiene | Any React hydration/render error, uncaught exception, or ECharts/MapLibre 0px height |

## 3. QA Output Mapping (`QATestReport`)
- Map build/TS errors -> `category: "compile_error"`.
- Map Playwright assertion / missing UI state / console error -> `category: "test_failure"` or `"requirement_gap"`.
- Emit concise `repair_hint` citing exact `Check ID`, component file, and selector/CSS fix (`<= 120 words`).
