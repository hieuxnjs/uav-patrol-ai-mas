from __future__ import annotations

from dataclasses import dataclass


class CommandPolicyError(ValueError):
    """Raised when a command_id is not in the sandbox allowlist."""


@dataclass(frozen=True)
class AllowedCommand:
    command_id: str
    argv: list[str]
    runtime: str  # "java" | "python" | "node" | "k6"


ALLOWED_COMMANDS: dict[str, AllowedCommand] = {
    "maven_test": AllowedCommand(
        "maven_test",
        ["bash", "-c", "if [ -x ./mvnw ]; then ./mvnw -B -q test; else mvn -B -q test; fi"],
        "java",
    ),
    "maven_compile": AllowedCommand(
        "maven_compile",
        ["bash", "-c", "if [ -x ./mvnw ]; then ./mvnw -B -q test-compile; else mvn -B -q test-compile; fi"],
        "java",
    ),
    "pytest": AllowedCommand(
        "pytest",
        ["python3", "-m", "pytest", "-q", "--junitxml=target/pytest-junit.xml"],
        "python",
    ),
    "frontend_typecheck": AllowedCommand(
        "frontend_typecheck",
        ["npx", "tsc", "--noEmit"],
        "node",
    ),
    "frontend_build": AllowedCommand(
        "frontend_build",
        ["npm", "run", "build"],
        "node",
    ),
    "frontend_test": AllowedCommand(
        "frontend_test",
        ["npm", "test", "--", "--run"],
        "node",
    ),
    "playwright_smoke": AllowedCommand(
        "playwright_smoke",
        ["bash", "-c", "npx tsc --noEmit && npm run build && npx playwright test --reporter=json > target/playwright-results.json"],
        "node",
    ),
    "k6_smoke": AllowedCommand(
        "k6_smoke",
        ["k6", "run", "--summary-export=target/k6-summary.json", "tests/load/smoke.js"],
        "k6",
    ),
}


class CommandPolicy:
    """Maps static command IDs to allowlisted commands; never executes arbitrary LLM shell strings."""

    @staticmethod
    def resolve(command_id: str) -> AllowedCommand:
        cmd = ALLOWED_COMMANDS.get(command_id)
        if cmd is None:
            raise CommandPolicyError(f"Command '{command_id}' is not allowlisted.")
        return cmd

    @staticmethod
    def infer_command_id(language: str, requested_id: str = "auto") -> str:
        if requested_id and requested_id != "auto":
            CommandPolicy.resolve(requested_id)
            return requested_id
        lang = language.lower().strip()
        if lang == "python":
            return "pytest"
        if lang in ("typescript", "javascript", "react", "tsx", "jsx"):
            return "frontend_build"
        return "maven_test"
