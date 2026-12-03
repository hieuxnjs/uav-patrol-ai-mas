from __future__ import annotations

import json
from typing import Any

from app.agents.base import BaseAgent
from app.schemas.architecture import ArchitectureOutput
from app.schemas.handoff import build_ba_to_architect_handoff
from app.services.backend_skill_service import BackendSkillService
from app.services.design_system_service import DesignSystemService


class ArchitectAgent(BaseAgent):
    agent_name = "Architect"
    model_alias = "architect"
    prompt_version = "architect-v2"
    max_output_tokens = 1200

    async def run(
        self,
        task_id: str,
        ba_artifact: dict[str, Any],
        project_summary: str,
        language: str,
        framework: str,
        file_tree: list[str],
        max_changed_files: int = 5,
        artifact_version: int = 1,
    ) -> tuple[ArchitectureOutput, str, str]:
        # Keep BA context compact via standardized TASK_HANDOFF envelope
        ba_handoff = build_ba_to_architect_handoff(task_id=task_id, ba_artifact=ba_artifact)
        compact_ba = ba_handoff.payload

        is_fe = DesignSystemService.is_frontend_task(
            language=language,
            framework=framework,
            text=f"{project_summary} {compact_ba.get('summary', '')}",
            file_tree=file_tree,
        )
        filtered_tree = DesignSystemService.filter_file_tree(file_tree, is_frontend=is_fe, limit=100)
        tree_preview = "\n".join(filtered_tree)

        fe_block = ""
        be_block = ""
        selected_be: list[str] = []
        schema_dict: dict[str, Any] = {
            "design_summary": "Concise technical approach",
            "impacted_components": ["ComponentName"],
            "allowed_files": ["relative/path/File1.java"],
            "forbidden_files": [".env", "application-prod.yml"],
            "api_changes": ["None or endpoint description"],
            "data_changes": ["None or schema change"],
            "implementation_steps": ["Step 1", "Step 2"],
            "test_plan": ["TestCaseName: expected behavior"],
            "risks": ["Risk 1"],
            "missing_information": [],
        }
        if is_fe:
            skill_body = DesignSystemService.load_skill_body("ui-ux-pro-max")
            preset = DesignSystemService.resolve_preset(
                f"{compact_ba.get('summary', '')} {json.dumps(compact_ba.get('user_stories', []), ensure_ascii=False)}"
            )
            preset_json = json.dumps(preset, ensure_ascii=False, separators=(",", ":"))
            screen_guide = DesignSystemService.resolve_screen_guidance(preset["page"])
            fe_block = (
                f"\n[UI DESIGN SKILL]\n{skill_body}\n"
                f"Screen spec ({preset['page']}): {screen_guide}\n"
                f"Pre-resolved UAV UI preset (adapt only if BA requires): {preset_json}\n"
            )
            schema_dict["ui_spec"] = preset
        elif BackendSkillService.is_java_backend_task(language=language, framework=framework, file_tree=filtered_tree):
            selected_be = BackendSkillService.select_skills(
                f"{project_summary} {compact_ba.get('summary', '')} {json.dumps(compact_ba.get('acceptance_criteria', []), ensure_ascii=False)}",
                max_skills=2,
            )
            be_skill_text = BackendSkillService.load_selected_skills(selected_be, max_chars_per_skill=1600)
            be_block = (
                f"\n{be_skill_text}\n"
                f"Test Plan Rule: Include concrete JUnit/slice/concurrency/SQL-count cases in test_plan matching selected skills.\n"
            )
            schema_dict["backend_skills"] = selected_be

        schema_hint = json.dumps(schema_dict, ensure_ascii=False)

        prompt = (
            f"Goal: Produce a minimal technical plan and bounded allowed_files list.\n"
            f"Constraints: NEVER output a patch/diff. Keep allowed_files <= {max_changed_files} files from the repository file tree. "
            f"Always include .env and secret/config files in forbidden_files.\n"
            f"Stack: language={language}, framework={framework}\n"
            f"Project summary: {project_summary[:800]}\n"
            f"BA TASK_HANDOFF: {ba_handoff.to_compact_json()}\n"
            f"{fe_block}{be_block}"
            f"Repository file tree:\n{tree_preview}\n"
            f"Output schema (JSON only): {schema_hint}"
        )

        return await self.invoke_structured(
            task_id=task_id,
            purpose="technical_design",
            user_prompt=prompt,
            schema_cls=ArchitectureOutput,
            artifact_version=artifact_version,
        )
