from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.agents.base import BaseAgent
from app.core.config import get_settings
from app.sandbox.workspace import SafeWorkspaceTools
from app.schemas.handoff import build_architect_to_developer_handoff, build_tester_to_developer_handoff
from app.schemas.patch import DeveloperPatchOutput
from app.services.backend_skill_service import BackendSkillService
from app.services.design_system_service import DesignSystemService


class DeveloperAgent(BaseAgent):
    agent_name = "Developer"
    model_alias = "developer"
    prompt_version = "developer-v2"
    max_output_tokens = 1500

    def _collect_allowed_file_contents(
        self, workspace_path: Path, allowed_files: list[str], end_line: int = 220, is_fe: bool = False
    ) -> str:
        tools = SafeWorkspaceTools(workspace_path)
        chunks: list[str] = []
        for rel in allowed_files[:8]:
            limit = end_line
            if is_fe and (rel.endswith((".json", ".css")) or "/types/" in f"/{rel}" or rel.endswith("api.ts")):
                limit = min(end_line, 120)
            try:
                content = tools.read_file(rel, start_line=1, end_line=limit)
                chunks.append(f"=== FILE: {rel} ===\n{content}")
            except FileNotFoundError:
                chunks.append(f"=== FILE: {rel} (NEW FILE) ===")
            except Exception as exc:
                chunks.append(f"=== FILE: {rel} (UNREADABLE: {exc}) ===")
        return "\n\n".join(chunks)

    @staticmethod
    def _is_fe_context(architecture_artifact: dict[str, Any], allowed_files: list[str]) -> bool:
        return bool(architecture_artifact.get("ui_spec")) or DesignSystemService.is_frontend_task(
            file_tree=allowed_files
        )

    async def run(
        self,
        task_id: str,
        workspace_path: Path,
        architecture_artifact: dict[str, Any],
        ba_artifact: dict[str, Any],
        max_changed_files: int = 5,
        artifact_version: int = 1,
    ) -> tuple[DeveloperPatchOutput, str, str]:
        allowed_files = architecture_artifact.get("allowed_files", [])
        is_fe = self._is_fe_context(architecture_artifact, allowed_files)
        file_contents = self._collect_allowed_file_contents(
            workspace_path, allowed_files, end_line=160 if is_fe else 220, is_fe=is_fe
        )

        fe_block = ""
        be_block = ""
        if is_fe:
            fe_design = DesignSystemService.load_skill_body("frontend-design", max_chars=2100)
            tw_design = DesignSystemService.load_skill_body("tailwind-design-system", max_chars=2100)
            ui_spec = architecture_artifact.get("ui_spec")
            ui_spec_line = f"UI Design Spec: {json.dumps(ui_spec, ensure_ascii=False)}\n" if ui_spec else ""
            page_name = (ui_spec or {}).get("page") or DesignSystemService.detect_page_name(
                architecture_artifact.get("design_summary", "")
            )
            screen_guide = f"Screen Layout Guide ({page_name}): {DesignSystemService.resolve_screen_guidance(page_name)}\n"
            fe_block = (
                f"{ui_spec_line}{screen_guide}"
                f"[FRONTEND DESIGN SKILL]\n{fe_design}\n[TAILWIND DESIGN SKILL]\n{tw_design}\n"
            )
        elif BackendSkillService.is_java_backend_task(file_tree=allowed_files):
            chosen_be = list(architecture_artifact.get("backend_skills") or [])[:2]
            if not chosen_be:
                context_text = (
                    f"{architecture_artifact.get('design_summary', '')} "
                    f"{json.dumps(architecture_artifact.get('implementation_steps', []), ensure_ascii=False)} "
                    f"{json.dumps(ba_artifact.get('acceptance_criteria', []), ensure_ascii=False)}"
                )
                chosen_be = BackendSkillService.select_skills(context_text, allowed_files=allowed_files, max_skills=2)
            loaded_be = BackendSkillService.load_selected_skills(chosen_be, max_chars_per_skill=2000)
            if loaded_be:
                be_block = f"{loaded_be}\n"

        prev_max = self.max_output_tokens
        if is_fe:
            self.max_output_tokens = max(prev_max, get_settings().developer_fe_max_output_tokens)

        schema_hint = json.dumps(
            {
                "patch": "--- a/path/to/file\n+++ b/path/to/file\n@@ -1,3 +1,4 @@\n...",
                "changed_files": ["path/to/file"],
                "summary": "Short description of patch",
                "assumptions": [],
                "commands_to_test": ["frontend_build"] if is_fe else ["maven_test"],
                "missing_information": [],
            },
            ensure_ascii=False,
        )

        arch_handoff = build_architect_to_developer_handoff(
            task_id=task_id,
            architecture_artifact=architecture_artifact,
            ba_artifact=ba_artifact,
        )
        prompt = (
            f"Goal: Implement the approved plan using a small, valid unified git diff.\n"
            f"Constraints:\n"
            f"- Modify ONLY files listed in allowed_files: {json.dumps(allowed_files)}\n"
            f"- Maximum {max_changed_files} changed files.\n"
            f"- Output a valid unified diff in 'patch' (with --- a/... and +++ b/... headers and accurate @@ hunk line numbers).\n"
            f"- NEVER modify .env, secrets, or disable tests.\n"
            f"Architect TASK_HANDOFF: {arch_handoff.to_compact_json()}\n"
            f"{fe_block}{be_block}"
            f"Allowed file contents (line-numbered):\n{file_contents}\n"
            f"Output schema (JSON only): {schema_hint}"
        )

        try:
            return await self.invoke_structured(
                task_id=task_id,
                purpose="code_patch_generation",
                user_prompt=prompt,
                schema_cls=DeveloperPatchOutput,
                artifact_version=artifact_version,
            )
        finally:
            self.max_output_tokens = prev_max

    async def run_repair(
        self,
        task_id: str,
        workspace_path: Path,
        architecture_artifact: dict[str, Any],
        qa_report: dict[str, Any],
        current_diff: str,
        repair_attempt: int,
        max_changed_files: int = 5,
    ) -> tuple[DeveloperPatchOutput, str, str]:
        allowed_files = architecture_artifact.get("allowed_files", [])
        is_fe = self._is_fe_context(architecture_artifact, allowed_files)
        file_contents = self._collect_allowed_file_contents(workspace_path, allowed_files)
        reviewer_skill = ""
        if is_fe:
            reviewer_skill = (
                f"[WEB DESIGN REVIEWER SKILL]\n{DesignSystemService.load_skill_body('web-design-reviewer', max_chars=2000)}\n"
            )
        elif BackendSkillService.is_java_backend_task(file_tree=allowed_files):
            repair_be = BackendSkillService.select_skills(
                f"{qa_report.get('failure_summary', '')} {qa_report.get('repair_hint', '')}",
                allowed_files=allowed_files,
                qa_failed=True,
                max_skills=2,
            )
            loaded_be = BackendSkillService.load_selected_skills(repair_be, max_chars_per_skill=1800)
            if loaded_be:
                reviewer_skill = f"{loaded_be}\n"

        schema_hint = json.dumps(
            {
                "patch": "--- a/path/to/file\n+++ b/path/to/file\n@@ -1,3 +1,4 @@\n...",
                "changed_files": ["path/to/file"],
                "summary": "Targeted fix for QA failure",
                "assumptions": [],
                "commands_to_test": ["frontend_build"] if is_fe else ["maven_test"],
                "missing_information": [],
            },
            ensure_ascii=False,
        )

        tester_handoff = build_tester_to_developer_handoff(task_id=task_id, qa_report=qa_report)

        prompt = (
            f"Goal: Fix ONLY the reported QA failure (Repair attempt {repair_attempt}/3) with a clean unified diff against the base commit.\n"
            f"Constraints: Modify ONLY allowed_files={json.dumps(allowed_files)}. Max {max_changed_files} files.\n"
            f"{reviewer_skill}"
            f"Tester REPAIR_REQUEST: {tester_handoff.to_compact_json()}\n"
            f"Previous diff:\n{current_diff[:2000]}\n"
            f"Base file contents (line-numbered):\n{file_contents}\n"
            f"Output schema (JSON only): {schema_hint}"
        )

        return await self.invoke_structured(
            task_id=task_id,
            purpose=f"repair_attempt_{repair_attempt}",
            user_prompt=prompt,
            schema_cls=DeveloperPatchOutput,
            artifact_version=repair_attempt + 1,
            cacheable=False,
            agent_name_override="Repair",
        )
