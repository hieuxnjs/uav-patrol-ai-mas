---
name: ui-ux-pro-max
description: Compact UI/UX & Design System generator for Architect Agent (distilled from nextlevelbuilder/ui-ux-pro-max-skill for UAV Patrol).
source_repo: nextlevelbuilder/ui-ux-pro-max-skill
target_agents: [Architect]
load_when: task_domain == "frontend" or ui_keywords_detected
est_tokens_formula: chars // 4 (body_only ~640, full ~730)
version: "1.0"
---

# UI/UX Pro Max — Architect Compact Skill

## 1. Workflow (Deterministic-First)
1. Domain: `UAV Command & Monitoring Center` (desktop-first `>=1280px`, dark ops).
2. Pre-Lookup: Call `DesignSystemService.resolve(page)` before LLM token/color choices.
3. Output: Emit `ui_spec` JSON inside `ArchitectureOutput` (never raw CSS/TSX).

## 2. UAV Patrol Design Matrix
- **Theme**: `#0B1120` canvas, `#111827` surface, `#1E293B` elevated/border, `#F8FAFC` text.
- **Accents**: `#2563EB` (command), `#06B6D4` (telemetry); max 2 accents/view.
- **Status (Dual-Encoded)**: `ACTIVE` `#10B981`, `WARN` `#F59E0B`, `CRITICAL` `#EF4444`, `OFFLINE` `#64748B` (color + text label required).
- **Typography**: `Inter` (UI) + `JetBrains Mono` (`tabular-nums` for coords/battery/altitude).
- **Priority**: Video + Map `>=60%` viewport; KPI strip `<=88px` height.
- **Libraries**: `shadcn/ui` + Tailwind, `Apache ECharts`, `Leaflet` + OpenStreetMap (default 2D per Project 2 spec; `MapLibre GL JS` optional).

## 3. Screen-to-Component Blueprint
| Page | Layout | Components |
|---|---|---|
| `Overview` | `sidebar-dashboard` | `FleetKpiBar`, `ActiveMissionTable`, `AlertSummaryChart`, `PatrolMapPreview` |
| `LiveMonitoring` | `ops-split-canvas` | `UavStatusCard`, `LiveVideoPanel`, `PatrolMap`, `DetectionEventList`, `AlertPanel` |
| `MissionManagement` | `sidebar-table-drawer` | `MissionFilterBar`, `MissionTable`, `MissionDetailDrawer`, `WaypointsPreview` |
| `DetectionEvents` | `split-feed-inspector` | `DetectionFilterBar`, `DetectionEventTable`, `FrameSnapshotModal` |
| `AlertCenter` | `priority-triage-split` | `AlertSeverityTabs`, `AlertQueueList`, `AlertActionConfirmDialog` |
| `Analytics` | `kpi-chart-grid` | `DateRangeToolbar`, `DetectionTrendChart`, `AlertFrequencyChart`, `UavEfficiencyChart` |

## 4. Mandatory `ui_spec` JSON
```json
{
  "page": "LiveMonitoring",
  "design_system": {"theme": "dark", "primary_color": "#2563EB", "background": "#0B1120", "surface": "#111827", "font_ui": "Inter", "font_mono": "JetBrains Mono"},
  "layout": {"type": "ops-split-canvas", "sidebar": true, "header": true, "primary_canvas_ratio": ">=60%"},
  "components": ["UavStatusCard", "LiveVideoPanel", "PatrolMap", "DetectionEventList", "AlertPanel"],
  "states_required": ["loading", "empty", "error", "ws_disconnected"],
  "libraries": ["shadcn/ui", "echarts", "leaflet"],
  "responsive": true,
  "accessibility": true
}
```

## 5. Reject Anti-Patterns & Handoff Guard
- Reject marketing heroes, rainbow gradients, >2 bright accents, KPI cards >25% height on `LiveMonitoring`, color-only status dots, critical UAV actions without confirm dialog.
- **Handoff Rule (`Architect -> Developer`)**: Pass compact `TECHNICAL_SPEC` (`allowed_files`, `ui_spec`, `api_contract`, `do_not_modify_api_contract_without_approval=true`) instead of raw BA prose.
