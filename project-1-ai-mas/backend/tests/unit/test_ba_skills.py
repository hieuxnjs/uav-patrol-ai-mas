from __future__ import annotations

import json

from app.llm.token_budget import estimate_tokens
from app.schemas.ba import BAOutput
from app.services.ba_skill_service import ALL_BA_SKILLS, BA_SCHEMAS_ROOT, BASkillService


def test_ba_charter_prompts_skills_and_schemas_exist_and_compact():
    charter = BASkillService.load_agent_charter(max_chars=4000)
    assert charter
    assert estimate_tokens(charter) <= 450

    sys_prompt = BASkillService.load_prompt_template("system", max_chars=2000)
    analysis_prompt = BASkillService.load_prompt_template("analysis", max_chars=2000)
    assert sys_prompt and analysis_prompt
    assert estimate_tokens(sys_prompt) <= 150
    assert estimate_tokens(analysis_prompt) <= 180

    assert len(ALL_BA_SKILLS) == 8
    for skill in ALL_BA_SKILLS:
        body = BASkillService.load_skill_body(skill, max_chars=4000)
        assert body, f"Missing BA skill: {skill}"
        assert not body.startswith("---")
        assert estimate_tokens(body) <= 350

    for schema_name in (
        "requirements.schema.json",
        "user-story.schema.json",
        "use-case.schema.json",
        "backlog.schema.json",
    ):
        schema_path = BA_SCHEMAS_ROOT / schema_name
        assert schema_path.exists()
        parsed = json.loads(schema_path.read_text(encoding="utf-8"))
        assert "$schema" in parsed


def test_ba_skill_router_selects_max_two_skills_and_stays_under_budget():
    # Ambiguous short request -> elicitation + validation
    s1 = BASkillService.select_skills("Detect intruder")
    assert s1 == ["requirement-elicitation", "requirement-validation"]

    # Standard SDD request -> requirement analysis + user story / use case
    s2 = BASkillService.select_skills(
        "Hệ thống phát hiện người xâm nhập vào khu vực cấm bằng video từ UAV và gửi cảnh báo cho quản trị viên"
    )
    assert s2 == ["requirement-analysis", "user-story-use-case"]

    # Backlog / Sprint breakdown
    s3 = BASkillService.select_skills("Create Epic and Sprint backlog with dependencies for UAV Patrol")
    assert s3 == ["backlog-management", "sprint-planning"]

    # Change impact
    s4 = BASkillService.select_skills("Analyze change impact on API and tests when AI Model 2 schema updates")
    assert s4 == ["change-impact-analysis", "requirement-traceability"]

    loaded = BASkillService.load_selected_skills(s2)
    assert estimate_tokens(loaded) <= 650


def test_ba_output_supports_full_sdd_and_traceability_ids():
    out = BAOutput.model_validate(
        {
            "task_id": "t-ba-1",
            "agent_name": "BA",
            "model_id": "groq/llama-3.3-70b-versatile",
            "status": "READY_FOR_ARCHITECT",
            "summary": "Detect person entering restricted zone from UAV video and alert admin",
            "functional_requirements": [
                {"id": "FR-001", "description": "Ingest simulated UAV video", "priority": "P0"},
                {"id": "FR-002", "description": "Check detection coordinates against restricted zone", "priority": "P0"},
            ],
            "non_functional_requirements": [
                {"id": "NFR-001", "description": "Deduplicate repeated eventId", "priority": "P0"},
            ],
            "user_stories": [
                {
                    "id": "US-01",
                    "epic_id": "EPIC-001",
                    "requirement_ids": ["FR-001", "FR-002"],
                    "actor": "Administrator",
                    "action": "Receive realtime alert when person enters restricted zone",
                    "value": "Respond quickly to security events",
                }
            ],
            "use_cases": [
                {
                    "id": "UC-001",
                    "title": "Restricted Zone Intrusion Alert",
                    "main_flow": ["1. Vision Worker emits detection", "2. Backend saves event and alerts Dashboard"],
                    "exception_flows": ["Duplicate eventId is ignored idempotently"],
                }
            ],
            "acceptance_criteria": [
                {
                    "id": "AC-01",
                    "given": "Mission is PATROLLING and restricted zone exists",
                    "when": "Vision Worker detects person inside zone",
                    "then": "Backend persists 1 event, notifies Dashboard, and image URL is retrievable",
                }
            ],
            "backlog_items": [
                {
                    "epic_id": "EPIC-001",
                    "story_id": "US-01",
                    "task_id": "TASK-001",
                    "title": "Implement restricted zone detection rule and alert emission",
                    "priority": "P0",
                    "depends_on": [],
                }
            ],
        }
    )
    assert out.status == "READY_FOR_ARCHITECT"
    assert out.functional_requirements[0].id == "FR-001"
    assert out.backlog_items[0].task_id == "TASK-001"
