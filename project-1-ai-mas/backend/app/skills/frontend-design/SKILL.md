---
name: frontend-design
description: High-craft React/TSX generation rules for Developer Agent (distilled from anthropics/skills frontend-design for UAV Patrol UI).
source_repo: anthropics/skills (frontend-design)
target_agents: [Developer, Repair]
load_when: task_domain == "frontend" and allowed_files_has_tsx
est_tokens_formula: chars // 4 (body_only ~505, full ~562)
version: "1.0"
---

# Frontend Design — Developer Compact Skill

## 1. Execution Protocol
1. **Consume Contract**: Read `ui_spec` from `architecture_artifact` first; do NOT invent colors, fonts, or extra pages.
2. **Ground Subject**: Build for UAV Control Operators — information clarity, fast triage, zero decorative clutter.
3. **Scope Guard**: Modify ONLY `allowed_files`; keep components small, typed, and reusable under `src/components/`.

## 2. Anti-"AI Slop" Discipline
- **NO** generic white SaaS cards, purple/pink gradients, oversized marketing padding, or placeholder lorem text.
- **NO** repetitive arrow icons on every button or `ALL-CAPS` eyebrow clutter.
- **YES** crisp 1px borders (`border-slate-800`), clear typographic hierarchy, dense scannable telemetry, and intentional focal zones (Video + Map dominate `LiveMonitoring`).

## 3. Mandatory UI & Resilience States
Every data-driven panel MUST handle all 4 states cleanly:
- `loading`: Skeleton matching panel geometry (no layout shift).
- `empty`: Actionable empty state (`"No active detections in selected window"`).
- `error`: Non-crashing inline banner + retry trigger.
- `ws_disconnected`: Explicit top/panel badge `"Telemetry Offline — Reconnecting"` + last-updated timestamp.

## 4. Interaction & Safety Rules
- **Critical Actions** (Abort Mission, Return-to-Home, Escalate/Resolve Alert): Wrap in `shadcn/ui` `AlertDialog` confirmation + show toast/inline status result.
- **Real API Wiring**: Bind to existing service/WebSocket hooks (`src/services/`, `src/hooks/`); keep mock fallback strictly typed and isolated if backend endpoint is not yet live.
- **Accessibility**: Contrast `>= 4.5:1`, visible `focus-visible` ring, semantic `<button>` / `aria-label` on icon-only controls, keyboard Escape closes dialogs/drawers.
- **Output Discipline**: Emit clean unified diff (`git diff` compatible) with zero unused imports or `console.log`. Never modify API contracts or `allowed_files` scope without approval, and never abbreviate diff hunks.
