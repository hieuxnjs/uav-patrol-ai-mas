from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

BA_ROOT = Path(__file__).resolve().parents[1] / "agents" / "ba"
BA_SKILLS_ROOT = BA_ROOT / "skills"
BA_PROMPTS_ROOT = BA_ROOT / "prompts"
BA_SCHEMAS_ROOT = BA_ROOT / "schemas"

ALL_BA_SKILLS: tuple[str, ...] = (
    "requirement-elicitation",
    "requirement-analysis",
    "user-story-use-case",
    "requirement-validation",
    "backlog-management",
    "requirement-traceability",
    "sprint-planning",
    "change-impact-analysis",
)

_BA_SKILL_KEYWORDS: dict[str, tuple[str, ...]] = {
    "requirement-elicitation": (
        "unclear",
        "clarify",
        "ambiguous",
        "mơ hồ",
        "làm rõ",
        "hỏi lại",
        "draft",
        "idea",
        "ý tưởng",
    ),
    "requirement-validation": (
        "validate",
        "conflict",
        "contradiction",
        "missing",
        "mâu thuẫn",
        "thiếu",
        "kiểm tra yêu cầu",
        "feasibility",
    ),
    "backlog-management": (
        "backlog",
        "epic",
        "decompose",
        "breakdown",
        "chia nhỏ",
        "phân rã",
        "priority",
        "dependency",
    ),
    "sprint-planning": (
        "sprint",
        "sprint goal",
        "definition of done",
        "dod",
        "kế hoạch sprint",
    ),
    "requirement-traceability": (
        "trace",
        "traceability",
        "matrix",
        "truy vết",
        "testcase",
        "tc-",
    ),
    "change-impact-analysis": (
        "change",
        "impact",
        "modify",
        "thay đổi",
        "ảnh hưởng",
        "cập nhật yêu cầu",
        "refactor",
    ),
}


def _strip_frontmatter(raw: str, max_chars: int) -> str:
    cleaned = raw.strip()
    match = re.match(r"^---\s*\n.*?\n---\s*\n(.*)$", cleaned, flags=re.DOTALL)
    body = match.group(1).strip() if match else cleaned
    return body[:max_chars]


class BASkillService:
    """Loads BA prompts/AGENT.md and selects at most 2 BA skills per LangGraph call."""

    @staticmethod
    def load_agent_charter(max_chars: int = 1600) -> str:
        path = BA_ROOT / "AGENT.md"
        if not path.exists():
            return ""
        return _strip_frontmatter(path.read_text(encoding="utf-8"), max_chars=max_chars)

    @staticmethod
    def load_prompt_template(name: str, max_chars: int = 1200) -> str:
        path = BA_PROMPTS_ROOT / f"{name}.md"
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8").strip()[:max_chars]

    @staticmethod
    def load_skill_body(skill_name: str, max_chars: int = 1400) -> str:
        if skill_name not in ALL_BA_SKILLS:
            return ""
        path = BA_SKILLS_ROOT / skill_name / "SKILL.md"
        if not path.exists():
            return ""
        return _strip_frontmatter(path.read_text(encoding="utf-8"), max_chars=max_chars)

    @classmethod
    def select_skills(
        cls,
        user_request: str,
        clarifications: str = "",
        max_skills: int = 2,
    ) -> list[str]:
        lowered = f"{user_request or ''} {clarifications or ''}".lower().strip()
        scores: dict[str, int] = {}
        for skill, keywords in _BA_SKILL_KEYWORDS.items():
            score = sum(2 if " " in kw else 1 for kw in keywords if kw in lowered)
            if score > 0:
                scores[skill] = score

        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))

        # Short or ambiguous request without clarifications -> elicit + validate first
        if not clarifications and len((user_request or "").split()) <= 8 and not ranked:
            return ["requirement-elicitation", "requirement-validation"][:max_skills]

        if ranked:
            top = ranked[0][0]
            if top in ("backlog-management", "sprint-planning"):
                pair = "sprint-planning" if top == "backlog-management" else "backlog-management"
                return [top, pair][:max_skills]
            if top in ("change-impact-analysis", "requirement-traceability"):
                pair = "requirement-traceability" if top == "change-impact-analysis" else "change-impact-analysis"
                return [top, pair][:max_skills]
            if top in ("requirement-elicitation", "requirement-validation"):
                pair = "requirement-validation" if top == "requirement-elicitation" else "requirement-elicitation"
                return [top, pair][:max_skills]

        # Standard SDD specification flow: FR/NFR analysis + User Story / Use Case / AC
        return ["requirement-analysis", "user-story-use-case"][:max_skills]

    @classmethod
    def load_selected_skills(cls, skill_names: Iterable[str], max_chars_per_skill: int = 1400) -> str:
        blocks: list[str] = []
        for name in skill_names:
            body = cls.load_skill_body(name, max_chars=max_chars_per_skill)
            if body:
                blocks.append(f"[BA SKILL: {name}]\n{body}")
        return "\n\n".join(blocks)
