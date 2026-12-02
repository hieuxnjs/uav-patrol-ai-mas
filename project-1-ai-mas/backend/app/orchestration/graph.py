from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from app.orchestration.nodes import OrchestratorNodes
from app.orchestration.routing import (
    route_after_architect,
    route_after_ba,
    route_after_developer,
    route_after_human_approval,
    route_after_qa,
    route_after_repair,
    route_after_validate,
    route_after_wait_arch,
    route_after_wait_ba,
)
from app.orchestration.state import TaskGraphState


def build_task_graph(nodes: OrchestratorNodes, checkpointer: MemorySaver | None = None):
    """Build the single central LangGraph orchestrator (Section 6)."""
    builder = StateGraph(TaskGraphState)

    builder.add_node("validate_input", nodes.validate_input)
    builder.add_node("run_ba", nodes.run_ba)
    builder.add_node("wait_user_ba", nodes.wait_user_ba)
    builder.add_node("run_architect", nodes.run_architect)
    builder.add_node("wait_arch_approval", nodes.wait_arch_approval)
    builder.add_node("run_developer", nodes.run_developer)
    builder.add_node("run_qa", nodes.run_qa)
    builder.add_node("run_repair", nodes.run_repair)
    builder.add_node("human_approval", nodes.human_approval)
    builder.add_node("deploy_demo", nodes.deploy_demo)

    builder.add_edge(START, "validate_input")
    builder.add_conditional_edges(
        "validate_input",
        route_after_validate,
        {"run_ba": "run_ba", "stop": END},
    )
    builder.add_conditional_edges(
        "run_ba",
        route_after_ba,
        {"wait_user_ba": "wait_user_ba", "run_architect": "run_architect", "stop": END},
    )
    builder.add_conditional_edges(
        "wait_user_ba",
        route_after_wait_ba,
        {"run_architect": "run_architect", "run_ba": "run_ba", "stop": END},
    )
    builder.add_conditional_edges(
        "run_architect",
        route_after_architect,
        {"wait_arch_approval": "wait_arch_approval", "run_developer": "run_developer", "stop": END},
    )
    builder.add_conditional_edges(
        "wait_arch_approval",
        route_after_wait_arch,
        {"run_developer": "run_developer", "stop": END},
    )
    builder.add_conditional_edges(
        "run_developer",
        route_after_developer,
        {"run_qa": "run_qa", "run_repair": "run_repair", "stop": END},
    )
    builder.add_conditional_edges(
        "run_qa",
        route_after_qa,
        {"human_approval": "human_approval", "run_repair": "run_repair", "stop": END},
    )
    builder.add_conditional_edges(
        "run_repair",
        route_after_repair,
        {"run_qa": "run_qa", "run_repair": "run_repair", "stop": END},
    )
    builder.add_conditional_edges(
        "human_approval",
        route_after_human_approval,
        {"deploy_demo": "deploy_demo", "stop": END},
    )
    builder.add_edge("deploy_demo", END)

    return builder.compile(checkpointer=checkpointer or MemorySaver())


def make_thread_config(task_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": task_id}, "recursion_limit": 30}


def make_resume_command(payload: dict[str, Any]) -> Command:
    return Command(resume=payload)
