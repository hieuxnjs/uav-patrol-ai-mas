from __future__ import annotations

from app.llm.token_budget import estimate_tokens
from app.sandbox.command_policy import CommandPolicy
from app.schemas.qa import BugReportItem, QAClassifierOutput, QATestReport
from app.services.tester_skill_service import ALL_TESTER_SKILLS, TesterSkillService


def test_tester_agent_md_and_nine_skills_exist_and_compact():
    charter = TesterSkillService.load_agent_charter(max_chars=4000)
    assert charter
    assert estimate_tokens(charter) <= 500

    assert len(ALL_TESTER_SKILLS) == 9
    for skill in ALL_TESTER_SKILLS:
        body = TesterSkillService.load_skill_body(skill, max_chars=4000)
        assert body, f"Missing tester skill: {skill}"
        assert not body.startswith("---")
        assert estimate_tokens(body) <= 450


def test_tester_skill_router_selects_max_two_relevant_skills():
    s_race = TesterSkillService.select_skills("Two workers claimed same job; OptimisticLockingFailureException race condition")
    assert len(s_race) == 2
    assert s_race[0] == "concurrency-testing"
    assert s_race[1] == "bug-analysis"

    s_n1 = TesterSkillService.select_skills("HHH90003004 N+1 query count increased on pagination endpoint")
    assert len(s_n1) == 2
    assert s_n1[0] == "database-performance-testing"
    assert s_n1[1] == "bug-analysis"

    s_media = TesterSkillService.select_skills("MinIO presign URL returned 403 and HLS m3u8 missing segments")
    assert len(s_media) == 2
    assert s_media[0] == "media-pipeline-testing"

    s_load = TesterSkillService.select_skills("k6 load test p95 http_req_duration exceeded 300ms")
    assert len(s_load) == 2
    assert s_load[0] == "load-performance-testing"

    loaded = TesterSkillService.load_selected_skills(s_race)
    assert estimate_tokens(loaded) <= 800


def test_qa_schemas_support_structured_bugs_and_recommendation():
    bug = BugReportItem(
        bug_id="BUG_001",
        severity="HIGH",
        category="race_condition",
        description="Duplicate processing job detected",
        reproduction_steps=["Create job", "Send concurrent claims"],
        evidence="Two workers claimed the same job",
        suggested_area="JobClaimService.claimJob",
    )
    clf = QAClassifierOutput(
        task_id="t-qa-1",
        agent_name="QA",
        model_id="gemini/gemini-2.5-flash",
        category="race_condition",
        failure_summary="Two workers claimed job simultaneously",
        repair_hint="Use atomic DB UPDATE ... WHERE owner IS NULL",
        bugs=[bug],
        recommendation="RETURN_TO_DEVELOPER",
    )
    assert clf.bugs[0].bug_id == "BUG_001"
    assert clf.recommendation == "RETURN_TO_DEVELOPER"

    report = QATestReport(
        task_id="t-qa-1",
        agent_name="QA",
        model_id="deterministic/sandbox",
        status="passed",
        build={"command": "mvn test", "exit_code": 0},
        tests={"total": 10, "passed": 10, "failed": 0, "skipped": 0},
        recommendation="PROCEED_TO_REVIEW",
    )
    assert report.bugs == []
    assert report.recommendation == "PROCEED_TO_REVIEW"


def test_k6_smoke_command_allowlisted():
    cmd = CommandPolicy.resolve("k6_smoke")
    assert cmd.runtime == "k6"
    assert "k6" in cmd.argv[0]
