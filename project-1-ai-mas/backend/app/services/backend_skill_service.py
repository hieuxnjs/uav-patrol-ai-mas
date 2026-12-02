from __future__ import annotations

from typing import Iterable

from app.services.design_system_service import DesignSystemService

_JAVA_LANGS = {"java", "kotlin"}
_JAVA_FRAMEWORKS = {"spring-boot", "spring", "springboot"}

# Keyword weights per specialized backend skill (kept compact & deterministic)
_SPECIALIZED_RULES: dict[str, tuple[str, ...]] = {
    "concurrency-control": (
        "race condition",
        "race",
        "concurrent",
        "concurrency",
        "deadlock",
        "lock",
        "@version",
        "optimistic",
        "pessimistic",
        "redisson",
        "lease",
        "idempoten",
        "duplicate",
        "trùng",
        "đồng thời",
        "hai worker",
        "claim",
    ),
    "jpa-query-performance": (
        "n+1",
        "query",
        "slow",
        "chậm",
        "latency",
        "pagination",
        "pageable",
        "entitygraph",
        "join fetch",
        "batch",
        "projection",
        "dto",
        "index",
        "hikari",
        "lazy",
        "danh sách",
        "hibernate",
    ),
    "media-ingestion-storage": (
        "minio",
        "s3",
        "presign",
        "presigned",
        "upload",
        "chunk",
        "resumable",
        "snapshot",
        "image",
        "media",
        "thumbnail",
        "objectkey",
        "base64",
        "hình ảnh",
        "lưu ảnh",
    ),
    "video-processing-streaming": (
        "hls",
        "ffmpeg",
        "ffprobe",
        "transcode",
        "transcoding",
        "m3u8",
        "stream",
        "streaming",
        "playback",
        "webrtc",
        "rtsp",
        "segment",
        "truyền video",
        "video",
    ),
    "async-messaging-reliability": (
        "outbox",
        "dual-write",
        "dual write",
        "kafka",
        "rabbitmq",
        "redis queue",
        "broker",
        "retry",
        "dlq",
        "circuit breaker",
        "resilience4j",
        "event",
        "worker",
        "async",
        "hàng đợi",
    ),
    "backend-testing-observability": (
        "test",
        "junit",
        "testcontainers",
        "benchmark",
        "statistics",
        "observability",
        "metrics",
        "actuator",
        "micrometer",
        "health",
        "kiểm thử",
    ),
}

ALL_BACKEND_SKILLS: tuple[str, ...] = (
    "spring-boot-engineering",
    "concurrency-control",
    "jpa-query-performance",
    "media-ingestion-storage",
    "video-processing-streaming",
    "async-messaging-reliability",
    "backend-testing-observability",
)


class BackendSkillService:
    """Selects at most 2 relevant Spring Boot / Media / Concurrency skills to optimize LLM tokens."""

    @staticmethod
    def is_java_backend_task(
        language: str = "",
        framework: str = "",
        file_tree: Iterable[str] | None = None,
    ) -> bool:
        lang = (language or "").lower().strip()
        fw = (framework or "").lower().strip()
        if lang in _JAVA_LANGS or fw in _JAVA_FRAMEWORKS:
            return True
        if file_tree:
            return any(f.endswith((".java", "pom.xml", "build.gradle", "build.gradle.kts")) for f in file_tree)
        return False

    @classmethod
    def select_skills(
        cls,
        text: str,
        allowed_files: Iterable[str] | None = None,
        qa_failed: bool = False,
        max_skills: int = 2,
    ) -> list[str]:
        combined = (text or "").lower()
        if allowed_files:
            combined += " " + " ".join(allowed_files).lower()

        scores: dict[str, int] = {}
        for skill, keywords in _SPECIALIZED_RULES.items():
            score = sum(2 if " " in kw else 1 for kw in keywords if kw in combined)
            if score > 0:
                scores[skill] = score

        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))

        selected: list[str] = []
        if qa_failed:
            selected.append("backend-testing-observability")
            for skill, _ in ranked:
                if skill not in selected and len(selected) < max_skills:
                    selected.append(skill)
            if len(selected) < max_skills:
                selected.append("spring-boot-engineering")
            return selected[:max_skills]

        # If 2 strong specialized domain skills match (e.g. concurrency+async or media+video), pick top 2;
        # if only 1 specialized skill matches, pair it with spring-boot-engineering baseline.
        if len(ranked) >= 2 and ranked[1][1] >= 2:
            selected = [ranked[0][0], ranked[1][0]]
        elif len(ranked) >= 1:
            top = ranked[0][0]
            if top == "spring-boot-engineering":
                selected = ["spring-boot-engineering", "backend-testing-observability"]
            else:
                selected = ["spring-boot-engineering", top]
        else:
            selected = ["spring-boot-engineering", "backend-testing-observability"]

        return selected[:max_skills]

    @staticmethod
    def load_selected_skills(skill_names: Iterable[str], max_chars_per_skill: int = 2000) -> str:
        blocks: list[str] = []
        for name in skill_names:
            if name not in ALL_BACKEND_SKILLS:
                continue
            body = DesignSystemService.load_skill_body(name, max_chars=max_chars_per_skill)
            if body:
                blocks.append(f"[BACKEND SKILL: {name}]\n{body}")
        return "\n\n".join(blocks)
