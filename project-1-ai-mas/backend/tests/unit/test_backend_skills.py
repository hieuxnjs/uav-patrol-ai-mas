from __future__ import annotations

from app.llm.token_budget import estimate_tokens
from app.schemas.architecture import ArchitectureOutput
from app.services.backend_skill_service import ALL_BACKEND_SKILLS, BackendSkillService
from app.services.design_system_service import DesignSystemService


def test_all_seven_backend_skills_exist_and_stay_token_compact():
    for skill in ALL_BACKEND_SKILLS:
        body = DesignSystemService.load_skill_body(skill, max_chars=4000)
        assert body, f"Missing skill body for {skill}"
        assert not body.startswith("---")
        tok = estimate_tokens(body)
        assert tok <= 550, f"Skill {skill} exceeded compact token ceiling: {tok}"


def test_backend_skill_router_selects_max_two_relevant_skills():
    # Case 1: N+1 / slow query
    s1 = BackendSkillService.select_skills("Sửa API lấy danh sách detections đang bị chậm do N+1 query pagination")
    assert len(s1) == 2
    assert "jpa-query-performance" in s1
    assert "spring-boot-engineering" in s1

    # Case 2: Race condition across two workers + outbox/queue
    s2 = BackendSkillService.select_skills(
        "Sửa lỗi hai Worker xử lý cùng video job race condition và outbox event retry"
    )
    assert len(s2) == 2
    assert "concurrency-control" in s2
    assert "async-messaging-reliability" in s2

    # Case 3: Media ingestion + HLS video streaming
    s3 = BackendSkillService.select_skills(
        "Tối ưu upload ảnh MinIO presigned URL và truyền video FFmpeg HLS lên Dashboard"
    )
    assert len(s3) == 2
    assert "media-ingestion-storage" in s3
    assert "video-processing-streaming" in s3

    # Case 4: QA failed repair mode always prioritizes testing & observability
    s4 = BackendSkillService.select_skills("OptimisticLockingFailureException failed in MissionServiceTest", qa_failed=True)
    assert len(s4) == 2
    assert s4[0] == "backend-testing-observability"


def test_java_vs_frontend_gating_prevents_cross_token_waste():
    assert BackendSkillService.is_java_backend_task(language="java", framework="spring-boot") is True
    assert BackendSkillService.is_java_backend_task(language="typescript", framework="react") is False
    assert (
        BackendSkillService.is_java_backend_task(file_tree=["src/pages/LiveMonitoring.tsx", "package.json"]) is False
    )

    loaded = BackendSkillService.load_selected_skills(["spring-boot-engineering", "jpa-query-performance"])
    assert estimate_tokens(loaded) <= 950


def test_architecture_output_accepts_backend_skills():
    out = ArchitectureOutput.model_validate(
        {
            "task_id": "t-be-1",
            "agent_name": "Architect",
            "model_id": "github/gpt-4o-mini",
            "design_summary": "Fix N+1 query on detections endpoint with DTO projection",
            "allowed_files": ["src/main/java/com/uav/DetectionRepository.java"],
            "implementation_steps": ["Add projection query"],
            "test_plan": ["DetectionRepositoryTest"],
            "backend_skills": ["spring-boot-engineering", "jpa-query-performance"],
        }
    )
    assert out.backend_skills == ["spring-boot-engineering", "jpa-query-performance"]
