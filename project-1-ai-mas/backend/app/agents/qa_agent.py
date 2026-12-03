from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.agents.base import BaseAgent
from app.sandbox.command_policy import CommandPolicy
from app.sandbox.runner import SandboxResult, SandboxRunner
from app.schemas.qa import BuildInfo, QAClassifierOutput, QATestReport, TestCounts, TestFailureDetail
from app.services.backend_skill_service import BackendSkillService
from app.services.design_system_service import DesignSystemService
from app.services.tester_skill_service import TesterSkillService


def extract_error_excerpt(stdout: str, stderr: str, max_lines: int = 40) -> str:
    combined = (stderr + "\n" + stdout).splitlines()
    error_lines = [
        line
        for line in combined
        if any(tok in line.lower() for tok in ("error", "fail", "exception", "assert", "cannot find symbol"))
    ]
    selected = error_lines[:max_lines] if error_lines else combined[-max_lines:]
    return "\n".join(selected)


class QAAgent(BaseAgent):
    agent_name = "QA"
    model_alias = "qa"
    prompt_version = "qa-v2"
    max_output_tokens = 900

    def __init__(self, gateway, sandbox_runner: SandboxRunner):
        super().__init__(gateway)
        self.sandbox_runner = sandbox_runner

    async def run(
        self,
        task_id: str,
        workspace_path: Path,
        language: str,
        requested_command_id: str,
        ba_artifact: dict[str, Any],
        patch_diff: str,
        artifact_version: int = 1,
    ) -> tuple[QATestReport, SandboxResult, str, str]:
        command_id = CommandPolicy.infer_command_id(language, requested_command_id)
        sandbox_res = self.sandbox_runner.run_command(workspace_path, command_id)

        summary = sandbox_res.test_summary or {}
        total = int(summary.get("total", 0))
        passed = int(summary.get("passed", 0))
        failed = int(summary.get("failed", 0))
        skipped = int(summary.get("skipped", 0))
        failures = [TestFailureDetail(**f) for f in summary.get("failures", [])]

        # Deterministic pass: no LLM call needed (Section 8.3)
        if sandbox_res.exit_code == 0 and failed == 0:
            report = QATestReport(
                artifact_version=artifact_version,
                task_id=task_id,
                agent_name=self.agent_name,
                model_id="deterministic/sandbox",
                status="passed",
                category="none",
                build=BuildInfo(command=sandbox_res.command, exit_code=0),
                tests=TestCounts(total=total, passed=passed, failed=0, skipped=skipped),
                passed_tests=passed,
                failed_tests=0,
                failures=[],
                failure_summary="",
                evidence=f"Sandbox command '{sandbox_res.command}' exited 0 in {sandbox_res.duration_ms}ms.",
                uncovered_criteria=[],
                repair_hint="",
                bugs=[],
                recommendation="PROCEED_TO_REVIEW",
            )
            return report, sandbox_res, "deterministic", "sandbox"

        # Environment error: fail closed without blaming code (Section 5.5)
        if sandbox_res.environment_error:
            excerpt = extract_error_excerpt(sandbox_res.stdout, sandbox_res.stderr, max_lines=20)
            report = QATestReport(
                artifact_version=artifact_version,
                task_id=task_id,
                agent_name=self.agent_name,
                model_id="deterministic/sandbox",
                status="failed",
                category="environment_error",
                build=BuildInfo(command=sandbox_res.command, exit_code=sandbox_res.exit_code),
                tests=TestCounts(total=total, passed=passed, failed=failed, skipped=skipped),
                passed_tests=passed,
                failed_tests=failed,
                failures=failures,
                failure_summary=f"Sandbox environment failure (exit={sandbox_res.exit_code}).",
                evidence=excerpt[:1000],
                uncovered_criteria=[],
                repair_hint="Check Docker sandbox image, runtime binary, or resource limits; do not mutate code.",
                bugs=[],
                recommendation="ABORT_ENVIRONMENT",
            )
            return report, sandbox_res, "deterministic", "sandbox"

        # Build/Test failed -> classify concisely with LLM using filtered excerpt + max 2 Tester skills
        excerpt = extract_error_excerpt(sandbox_res.stdout, sandbox_res.stderr)
        is_fe = DesignSystemService.is_frontend_task(language=language, text=patch_diff[:800])
        reviewer_block = ""
        if is_fe:
            reviewer_block = (
                f"[WEB DESIGN REVIEWER SKILL]\n{DesignSystemService.load_skill_body('web-design-reviewer', max_chars=2000)}\n"
            )
        else:
            selected_tester_skills = TesterSkillService.select_skills(
                f"{excerpt[:1000]} {json.dumps([f.model_dump() for f in failures], ensure_ascii=False)} {patch_diff[:600]}",
                is_repair_cycle=artifact_version > 1,
                max_skills=2,
            )
            loaded_tester = TesterSkillService.load_selected_skills(selected_tester_skills, max_chars_per_skill=1700)
            if loaded_tester:
                reviewer_block = f"{loaded_tester}\n"
            elif BackendSkillService.is_java_backend_task(language=language):
                obs_skill = BackendSkillService.load_selected_skills(
                    ["backend-testing-observability"], max_chars_per_skill=1600
                )
                if obs_skill:
                    reviewer_block = f"{obs_skill}\n"

        schema_hint = json.dumps(
            {
                "category": "compile_error|test_failure|dependency_error|requirement_gap|race_condition|n_plus_one_query|media_pipeline_error|api_contract_error",
                "failure_summary": "Concise root cause summary",
                "uncovered_criteria": ["AC-01"],
                "repair_hint": "Specific actionable fix hint",
                "bugs": [
                    {
                        "bug_id": "BUG_001",
                        "severity": "CRITICAL|HIGH|MEDIUM|LOW",
                        "category": "test_failure",
                        "description": "Root cause defect",
                        "reproduction_steps": ["Step 1"],
                        "evidence": "Failing assertion or SQL/log count",
                        "suggested_area": "Class/method to inspect",
                    }
                ],
                "recommendation": "RETURN_TO_DEVELOPER",
                "missing_information": [],
            },
            ensure_ascii=False,
        )
        prompt = (
            f"Goal: Classify the sandbox build/test failure and provide a short repair_hint.\n"
            f"{reviewer_block}"
            f"Acceptance Criteria: {json.dumps(ba_artifact.get('acceptance_criteria', []), ensure_ascii=False)}\n"
            f"Command: {sandbox_res.command} | Exit code: {sandbox_res.exit_code}\n"
            f"Structured failures: {json.dumps([f.model_dump() for f in failures], ensure_ascii=False)}\n"
            f"Filtered log excerpt:\n{excerpt[:2500]}\n"
            f"Patch excerpt:\n{patch_diff[:1200]}\n"
            f"Output schema (JSON only): {schema_hint}"
        )

        classifier_out, provider, model = await self.invoke_structured(
            task_id=task_id,
            purpose="qa_failure_classification",
            user_prompt=prompt,
            schema_cls=QAClassifierOutput,
            artifact_version=artifact_version,
            cacheable=False,
        )

        report = QATestReport(
            artifact_version=artifact_version,
            task_id=task_id,
            agent_name=self.agent_name,
            model_id=f"{provider}/{model}",
            status="failed",
            category=classifier_out.category,
            build=BuildInfo(command=sandbox_res.command, exit_code=sandbox_res.exit_code),
            tests=TestCounts(total=total, passed=passed, failed=failed, skipped=skipped),
            passed_tests=passed,
            failed_tests=failed,
            failures=failures,
            failure_summary=classifier_out.failure_summary,
            evidence=excerpt[:1000],
            uncovered_criteria=classifier_out.uncovered_criteria,
            repair_hint=classifier_out.repair_hint,
            bugs=classifier_out.bugs,
            recommendation=classifier_out.recommendation,
        )
        return report, sandbox_res, provider, model
