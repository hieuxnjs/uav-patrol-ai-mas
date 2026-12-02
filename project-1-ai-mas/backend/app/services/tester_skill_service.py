from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

TESTER_ROOT = Path(__file__).resolve().parents[1] / "agents" / "tester"
TESTER_SKILLS_ROOT = TESTER_ROOT / "skills"

ALL_TESTER_SKILLS: tuple[str, ...] = (
    "test-strategy",
    "unit-integration-testing",
    "api-contract-testing",
    "concurrency-testing",
    "database-performance-testing",
    "media-pipeline-testing",
    "load-performance-testing",
    "regression-testing",
    "bug-analysis",
)

_SKILL_KEYWORDS: dict[str, tuple[str, ...]] = {
    "concurrency-testing": (
        "race",
        "concurrent",
        "concurrency",
        "deadlock",
        "optimistic",
        "pessimistic",
        "duplicate",
        "lock",
        "claim",
        "worker",
        "@version",
        "countdownlatch",
    ),
    "database-performance-testing": (
        "n+1",
        "query count",
        "preparestatementcount",
        "hhh90003004",
        "lazyinitializationexception",
        "pagination",
        "pageable",
        "hibernate",
        "sql",
        "index",
        "entitygraph",
    ),
    "media-pipeline-testing": (
        "minio",
        "s3",
        "presign",
        "hls",
        "m3u8",
        "ffmpeg",
        "objectkey",
        "base64",
        "media",
        "snapshot",
        "video",
    ),
    "load-performance-testing": (
        "k6",
        "vus",
        "p95",
        "throughput",
        "load test",
        "http_req_duration",
        "http_req_failed",
        "websocket",
    ),
    "api-contract-testing": (
        "openapi",
        "schemathesis",
        "rest assured",
        "restassured",
        "problemdetail",
        "status code",
        "400",
        "404",
        "409",
        "validation",
        "mockmvc",
        "contract",
    ),
    "unit-integration-testing": (
        "junit",
        "mockito",
        "assertj",
        "testcontainers",
        "springboottest",
        "datajpatest",
        "webmvctest",
        "maven",
        "surefire",
        "pytest",
    ),
    "regression-testing": (
        "regression",
        "repair",
        "flaky",
        "disabled",
        "skipped",
    ),
    "test-strategy": (
        "test plan",
        "acceptance",
        "traceability",
        "coverage",
        "risk",
    ),
}


def _strip_frontmatter(raw: str, max_chars: int) -> str:
    cleaned = raw.strip()
    match = re.match(r"^---\s*\n.*?\n---\s*\n(.*)$", cleaned, flags=re.DOTALL)
    body = match.group(1).strip() if match else cleaned
    return body[:max_chars]


class TesterSkillService:
    """Loads Tester AGENT.md and selects at most 2 QA skills per invocation to minimize token cost."""

    @staticmethod
    def load_agent_charter(max_chars: int = 1800) -> str:
        agent_md = TESTER_ROOT / "AGENT.md"
        if not agent_md.exists():
            return ""
        return _strip_frontmatter(agent_md.read_text(encoding="utf-8"), max_chars=max_chars)

    @staticmethod
    def load_skill_body(skill_name: str, max_chars: int = 1800) -> str:
        if skill_name not in ALL_TESTER_SKILLS:
            return ""
        skill_path = TESTER_SKILLS_ROOT / skill_name / "SKILL.md"
        if not skill_path.exists():
            return ""
        return _strip_frontmatter(skill_path.read_text(encoding="utf-8"), max_chars=max_chars)

    @classmethod
    def select_skills(
        cls,
        text: str,
        is_repair_cycle: bool = False,
        max_skills: int = 2,
    ) -> list[str]:
        lowered = (text or "").lower()
        scores: dict[str, int] = {}
        for skill, keywords in _SKILL_KEYWORDS.items():
            score = sum(2 if " " in kw else 1 for kw in keywords if kw in lowered)
            if score > 0:
                scores[skill] = score

        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        selected: list[str] = []

        if ranked:
            selected.append(ranked[0][0])
        elif is_repair_cycle:
            selected.append("regression-testing")
        else:
            selected.append("unit-integration-testing")

        if "bug-analysis" not in selected and len(selected) < max_skills:
            selected.append("bug-analysis")

        return selected[:max_skills]

    @classmethod
    def load_selected_skills(cls, skill_names: Iterable[str], max_chars_per_skill: int = 1800) -> str:
        blocks: list[str] = []
        for name in skill_names:
            body = cls.load_skill_body(name, max_chars=max_chars_per_skill)
            if body:
                blocks.append(f"[TESTER SKILL: {name}]\n{body}")
        return "\n\n".join(blocks)
