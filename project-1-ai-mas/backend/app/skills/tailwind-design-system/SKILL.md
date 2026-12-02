---
name: tailwind-design-system
description: Tailwind CSS + shadcn/ui + ECharts/MapLibre token & component consistency rules (distilled from wshobson/agents tailwind-design-system).
source_repo: wshobson/agents (tailwind-design-system)
target_agents: [Developer, Repair]
load_when: task_domain == "frontend" and (needs_styling or needs_components)
est_tokens_formula: chars // 4 (body_only ~530, full ~589)
version: "1.0"
---

# Tailwind Design System — Developer Compact Skill

## 1. Token Architecture (CSS-First v4 + v3 Compatible)
Use semantic CSS variables (never raw random hexes in JSX):
```css
/* Tailwind v4 (@theme) / v3 (:root + .dark) */
--bg-canvas: #0B1120;      /* App shell */
--bg-surface: #111827;     /* Panels / cards */
--bg-elevated: #1E293B;    /* Popovers / active rows */
--border-subtle: #1E293B;
--text-primary: #F8FAFC;
--text-muted: #94A3B8;
--accent-primary: #2563EB; /* Command action */
--status-ok: #10B981;
--status-warn: #F59E0B;
--status-crit: #EF4444;
--status-off: #64748B;
```
- Enable dark class/variant cleanly (`@custom-variant dark (&:where(.dark, .dark *));` in v4 or `darkMode: "class"` in v3).

## 2. Component & Variant Rules (`shadcn/ui` + CVA)
- Reuse `shadcn/ui` primitives: `Button`, `Badge`, `Card`, `Dialog`, `AlertDialog`, `Table`, `Tabs`, `Select`, `Sheet`, `Tooltip`.
- Define variants via `class-variance-authority` (`cva`) + `cn()` helper.
- **Dual Status Badge Pattern** (mandatory):
  - Always render `[dot/icon] + [TEXT_LABEL]`, e.g. `ACTIVE`, `WARNING`, `CRITICAL`, `OFFLINE`.
- **Telemetry Numbers**: Apply `font-mono tabular-nums` to altitude, speed, battery %, lat/lng, timestamps, and KPI counts.

## 3. Layout & Visualization Sizing
- **Desktop Ops Shell**: Fixed collapsible sidebar (`220px–240px`), compact header (`48px–56px`), main workspace `min-h-0 flex-1`.
- **Live Monitoring Grid (12-col)**: Left/Center `col-span-8` (`LiveVideoPanel` + `PatrolMap` min-h `360px` each or split 50/50); Right `col-span-4` (`UavStatusCard` + `AlertPanel` + `DetectionEventList` scrollable).
- **Map (Leaflet / MapLibre)**: Container MUST have explicit `h-full min-h-[360px] w-full`; cleanup `map.remove()` on unmount; render UAV marker, numbered waypoints + polyline, geofence polygon, and person detection markers using status tokens.
- **Apache ECharts**: Wrap in ResizeObserver container; use dark theme palette (`#2563EB`, `#06B6D4`, `#F59E0B`, `#EF4444`); dispose instance on unmount.
