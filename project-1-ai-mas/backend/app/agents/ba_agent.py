from __future__ import annotations

import json
from typing import Any

from app.agents.base import BaseAgent
from app.schemas.ba import BAOutput
from app.services.ba_skill_service import BASkillService


class BAAgent(BaseAgent):
    agent_name = "BA"
    model_alias = "ba"
    prompt_version = "ba-v2"
    max_output_tokens = 900

    def build_system_prompt(self) -> str:
        custom = BASkillService.load_prompt_template("system", max_chars=800)
        if custom:
            return custom
        return super().build_system_prompt()

    async def run(
        self,
        task_id: str,
        user_request: str,
        project_summary: str,
        glossary: str,
        constraints: dict[str, Any],
        clarifications: str = "",
        artifact_version: int = 1,
    ) -> tuple[BAOutput, str, str]:
        selected_skills = BASkillService.select_skills(user_request, clarifications=clarifications, max_skills=2)
        skill_block = BASkillService.load_selected_skills(selected_skills, max_chars_per_skill=1300)
        analysis_directive = BASkillService.load_prompt_template("analysis", max_chars=900)

        schema_hint = json.dumps(
            {
                "status": "READY_FOR_ARCHITECT|NEEDS_CLARIFICATION",
                "summary": "Short summary of request",
                "functional_requirements": [{"id": "FR-001", "description": "...", "priority": "P0"}],
                "non_functional_requirements": [{"id": "NFR-001", "description": "...", "priority": "P0"}],
                "user_stories": [{"id": "US-01", "epic_id": "EPIC-001", "requirement_ids": ["FR-001"], "actor": "...", "action": "...", "value": "..."}],
                "use_cases": [{"id": "UC-001", "title": "...", "main_flow": ["1. ..."], "exception_flows": []}],
                "acceptance_criteria": [{"id": "AC-01", "given": "...", "when": "...", "then": "..."}],
                "backlog_items": [{"epic_id": "EPIC-001", "story_id": "US-01", "task_id": "TASK-001", "title": "...", "priority": "P0", "depends_on": []}],
                "assumptions": ["..."],
                "open_questions": ["Only critical blocking questions if info is missing, else []"],
                "out_of_scope": ["..."],
                "missing_information": [],
            },
            ensure_ascii=False,
        )

        prompt = (
            f"{analysis_directive}\n"
            f"{skill_block}\n"
            f"Project summary: {project_summary[:900]}\n"
            f"Glossary: {glossary[:700]}\n"
            f"Task constraints: {json.dumps(constraints)}\n"
            f"User request: {user_request}\n"
        )
        if clarifications:
            prompt += f"User clarifications: {clarifications}\n"
        prompt += f"Output schema (JSON only): {schema_hint}"

        return await self.invoke_structured(
            task_id=task_id,
            purpose="requirements_analysis",
            user_prompt=prompt,
            schema_cls=BAOutput,
            artifact_version=artifact_version,
        )
