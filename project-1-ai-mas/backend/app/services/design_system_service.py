from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SKILLS_ROOT = Path(__file__).resolve().parents[1] / "skills"

_FRONTEND_LANGS = {"typescript", "javascript", "tsx", "jsx"}
_FRONTEND_FRAMEWORKS = {"react", "vite", "nextjs", "next", "electron", "tailwind"}
_UI_KEYWORDS = (
    "ui",
    "ux",
    "frontend",
    "react",
    "dashboard",
    "component",
    "page",
    "sidebar",
    "map",
    "leaflet",
    "chart",
    "echarts",
    "tailwind",
    "shadcn",
    "live monitoring",
    "alert center",
    "giao diện",
    "màn hình",
    "bản đồ",
)
_IGNORED_TREE_PREFIXES = (
    "node_modules/",
    "dist/",
    "build/",
    ".vite/",
    "target/",
    ".git/",
)
_IGNORED_TREE_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "tsconfig.tsbuildinfo"}

_DEFAULT_DESIGN_SYSTEM: dict[str, str] = {
    "theme": "dark",
    "primary_color": "#2563EB",
    "background": "#0B1120",
    "surface": "#111827",
    "font_ui": "Inter",
    "font_mono": "JetBrains Mono",
}

_PAGE_PRESETS: dict[str, dict[str, Any]] = {
    "Overview": {
        "layout": {"type": "sidebar-dashboard", "sidebar": True, "header": True, "primary_canvas_ratio": ">=55%"},
        "components": ["FleetKpiBar", "ActiveMissionTable", "AlertSummaryChart", "PatrolMapPreview"],
        "libraries": ["shadcn/ui", "echarts", "leaflet"],
    },
    "LiveMonitoring": {
        "layout": {"type": "ops-split-canvas", "sidebar": True, "header": True, "primary_canvas_ratio": ">=60%"},
        "components": ["UavStatusCard", "LiveVideoPanel", "PatrolMap", "DetectionEventList", "AlertPanel"],
        "libraries": ["shadcn/ui", "leaflet"],
    },
    "MissionManagement": {
        "layout": {"type": "sidebar-table-drawer", "sidebar": True, "header": True, "primary_canvas_ratio": ">=55%"},
        "components": ["MissionFilterBar", "MissionTable", "MissionDetailDrawer", "WaypointsPreview"],
        "libraries": ["shadcn/ui", "leaflet"],
    },
    "DetectionEvents": {
        "layout": {"type": "split-feed-inspector", "sidebar": True, "header": True, "primary_canvas_ratio": ">=55%"},
        "components": ["DetectionFilterBar", "DetectionEventTable", "FrameSnapshotModal"],
        "libraries": ["shadcn/ui", "leaflet"],
    },
    "AlertCenter": {
        "layout": {"type": "priority-triage-split", "sidebar": True, "header": True, "primary_canvas_ratio": ">=55%"},
        "components": ["AlertSeverityTabs", "AlertQueueList", "AlertActionConfirmDialog"],
        "libraries": ["shadcn/ui"],
    },
    "Analytics": {
        "layout": {"type": "kpi-chart-grid", "sidebar": True, "header": True, "primary_canvas_ratio": ">=60%"},
        "components": ["DateRangeToolbar", "DetectionTrendChart", "AlertFrequencyChart", "UavEfficiencyChart"],
        "libraries": ["shadcn/ui", "echarts"],
    },
}


class DesignSystemService:
    """Deterministic skill & design-system resolver optimized for low LLM token usage."""

    @staticmethod
    def is_frontend_task(
        language: str = "",
        framework: str = "",
        text: str = "",
        file_tree: list[str] | None = None,
    ) -> bool:
        lang = (language or "").lower().strip()
        fw = (framework or "").lower().strip()
        if lang in _FRONTEND_LANGS or fw in _FRONTEND_FRAMEWORKS:
            return True
        if file_tree and any(f.endswith((".tsx", ".jsx", ".css")) for f in file_tree[:120]):
            return True
        lowered = (text or "").lower()
        return any(kw in lowered for kw in _UI_KEYWORDS)

    @staticmethod
    def load_skill_body(skill_name: str, max_chars: int = 2600) -> str:
        """Load SKILL.md without YAML frontmatter to minimize prompt token cost."""
        skill_path = SKILLS_ROOT / skill_name / "SKILL.md"
        if not skill_path.exists():
            return ""
        raw = skill_path.read_text(encoding="utf-8").strip()
        match = re.match(r"^---\s*\n.*?\n---\s*\n(.*)$", raw, flags=re.DOTALL)
        body = match.group(1).strip() if match else raw
        return body[:max_chars]

    @staticmethod
    def detect_page_name(text: str) -> str:
        lowered = (text or "").lower()
        if any(k in lowered for k in ("live monitoring", "live-monitoring", "giám sát trực tiếp", "video")):
            return "LiveMonitoring"
        if any(k in lowered for k in ("mission", "waypoint", "nhiệm vụ")):
            return "MissionManagement"
        if any(k in lowered for k in ("detection", "nhận diện", "đối tượng")):
            return "DetectionEvents"
        if any(k in lowered for k in ("alert", "cảnh báo")):
            return "AlertCenter"
        if any(k in lowered for k in ("analytic", "thống kê", "biểu đồ", "chart")):
            return "Analytics"
        return "Overview"

    @classmethod
    def resolve_preset(cls, text: str) -> dict[str, Any]:
        """Return compact deterministic UI spec preset for UAV Command Center."""
        page = cls.detect_page_name(text)
        preset = _PAGE_PRESETS.get(page, _PAGE_PRESETS["Overview"])
        return {
            "page": page,
            "design_system": dict(_DEFAULT_DESIGN_SYSTEM),
            "layout": dict(preset["layout"]),
            "components": list(preset["components"]),
            "states_required": ["loading", "empty", "error", "ws_disconnected"],
            "libraries": list(preset["libraries"]),
            "responsive": True,
            "accessibility": True,
        }

    @classmethod
    def resolve_preset_json(cls, text: str) -> str:
        return json.dumps(cls.resolve_preset(text), ensure_ascii=False, separators=(",", ":"))

    @staticmethod
    def resolve_screen_guidance(page_name: str) -> str:
        """Compact 1-line screen layout & safety guidance distilled from docs/component-specifications."""
        guidance = {
            "Overview": "KPI bar <=88px top + Leaflet fleet map preview + ECharts alert summary + ActiveMissionTable.",
            "LiveMonitoring": "12-col split: col-span-8 (>=65%) LiveVideoPanel + Leaflet PatrolMap; col-span-4 UavStatusCard (AlertDialog on RTH/Abort) + AlertPanel (Ack/Resolve confirm) + DetectionEventList.",
            "MissionManagement": "Filter bar + MissionTable + MissionDetailDrawer(Sheet) with WaypointsPreview; AlertDialog confirm on create/cancel/pause.",
            "DetectionEvents": "Filter bar (type/confidence/UAV) + DetectionEventTable + FrameSnapshotModal(Dialog) with bbox & mini map.",
            "AlertCenter": "Severity tabs(ALL/CRITICAL/WARNING/RESOLVED) + AlertQueueList + AlertActionConfirmDialog + audit trail.",
            "Analytics": "DateRangeToolbar + ECharts DetectionTrendChart, AlertFrequencyChart, UavEfficiencyChart (ResizeObserver + dispose).",
        }
        return guidance.get(page_name, guidance["Overview"])

    @staticmethod
    def filter_file_tree(file_tree: list[str], is_frontend: bool = False, limit: int = 100) -> list[str]:
        """Remove noisy build/lock paths and prioritize src/ files for frontend tasks."""
        cleaned = [
            f
            for f in file_tree
            if not f.startswith(_IGNORED_TREE_PREFIXES) and Path(f).name not in _IGNORED_TREE_FILES
        ]
        if is_frontend:
            cleaned.sort(key=lambda p: (0 if "/src/" in f"/{p}" else 1, p))
        return cleaned[:limit]
