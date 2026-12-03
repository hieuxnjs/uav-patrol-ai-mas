from __future__ import annotations

import json
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.sandbox.command_policy import AllowedCommand, CommandPolicy
from app.sandbox.runner import SandboxResult, SandboxRunner

MAX_LOG_CHARS = 8000


def _truncate(text: str, limit: int = MAX_LOG_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[: limit // 2] + "\n...[truncated]...\n" + text[-(limit // 2) :]


def collect_junit_summary(workspace_path: Path) -> dict[str, Any]:
    """Parse Surefire/pytest JUnit XML files if present in workspace."""
    xml_files = list(workspace_path.glob("target/surefire-reports/TEST-*.xml")) + list(
        workspace_path.glob("target/pytest-junit.xml")
    )
    if not xml_files:
        return {}

    total = failures = errors = skipped = 0
    failed_cases: list[dict[str, Any]] = []
    for xml_path in xml_files:
        try:
            tree = ET.parse(xml_path)
        except ET.ParseError:
            continue
        root = tree.getroot()
        suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
        for suite in suites:
            total += int(suite.attrib.get("tests", 0))
            failures += int(suite.attrib.get("failures", 0))
            errors += int(suite.attrib.get("errors", 0))
            skipped += int(suite.attrib.get("skipped", 0))
            for tc in suite.findall("testcase"):
                fail_el = tc.find("failure")
                err_el = tc.find("error")
                node = fail_el if fail_el is not None else err_el
                if node is not None:
                    name = f"{tc.attrib.get('classname', '')}.{tc.attrib.get('name', '')}".strip(".")
                    lines = (node.text or "").strip().splitlines()
                    failed_cases.append(
                        {
                            "test": name,
                            "category": "assertion_failure" if fail_el is not None else "runtime_error",
                            "message": node.attrib.get("message", "")[:400],
                            "relevant_stack_lines": lines[:12],
                        }
                    )

    failed = failures + errors
    passed = max(0, total - failed - skipped)
    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "failures": failed_cases,
    }


def collect_playwright_summary(workspace_path: Path) -> dict[str, Any]:
    """Parse Playwright JSON report if present in workspace."""
    report_candidates = [
        workspace_path / "target" / "playwright-results.json",
        workspace_path / "playwright-report" / "results.json",
    ]
    report_path = next((p for p in report_candidates if p.exists()), None)
    if report_path is None:
        return {}
    try:
        data = json.loads(report_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return {}

    stats = data.get("stats") or {}
    expected = int(stats.get("expected", 0))
    unexpected = int(stats.get("unexpected", 0))
    skipped = int(stats.get("skipped", 0))
    flaky = int(stats.get("flaky", 0))
    total = expected + unexpected + skipped + flaky
    failed_cases: list[dict[str, Any]] = []
    for suite in data.get("suites", []):
        for spec in suite.get("specs", []):
            if not spec.get("ok", True):
                failed_cases.append(
                    {
                        "test": spec.get("title", "playwright_spec"),
                        "category": "ui_assertion_failure",
                        "message": f"Playwright spec failed in {suite.get('title', 'suite')}"[:400],
                        "relevant_stack_lines": [],
                    }
                )
    return {
        "total": total,
        "passed": expected + flaky,
        "failed": unexpected,
        "skipped": skipped,
        "failures": failed_cases[:10],
    }


def collect_k6_summary(workspace_path: Path) -> dict[str, Any]:
    """Parse k6 JSON summary export (`target/k6-summary.json`) if present."""
    k6_path = workspace_path / "target" / "k6-summary.json"
    if not k6_path.exists():
        return {}
    try:
        data = json.loads(k6_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return {}

    metrics = data.get("metrics") or {}
    total = passed = failed = 0
    failed_cases: list[dict[str, Any]] = []
    for metric_name, m in metrics.items():
        thresholds = m.get("thresholds") or {}
        for expr, res in thresholds.items():
            total += 1
            if res.get("ok", True):
                passed += 1
            else:
                failed += 1
                failed_cases.append(
                    {
                        "test": f"k6.{metric_name}",
                        "category": "performance_threshold",
                        "message": f"Threshold '{expr}' failed (values={m.get('values', {})})"[:400],
                        "relevant_stack_lines": [],
                    }
                )
    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": 0,
        "failures": failed_cases[:10],
    }


def collect_test_summary(workspace_path: Path) -> dict[str, Any]:
    junit = collect_junit_summary(workspace_path)
    if junit:
        return junit
    pw = collect_playwright_summary(workspace_path)
    if pw:
        return pw
    return collect_k6_summary(workspace_path)


class DockerSandboxRunner(SandboxRunner):
    """Runs allowlisted build/test commands inside an unprivileged, network-disabled Docker container."""

    def build_docker_argv(self, workspace_path: Path, cmd: AllowedCommand) -> list[str]:
        settings = get_settings()
        image_map = {
            "python": settings.sandbox_docker_image_python,
            "node": settings.sandbox_docker_image_node,
            "java": settings.sandbox_docker_image_java,
            "k6": settings.sandbox_docker_image_k6,
        }
        image = image_map.get(cmd.runtime, settings.sandbox_docker_image_java)
        argv = [
            "docker",
            "run",
            "--rm",
            "--network=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            f"--cpus={settings.sandbox_cpu_limit}",
            f"--memory={settings.sandbox_memory_limit}",
            f"--pids-limit={settings.sandbox_pids_limit}",
            "-v",
            f"{workspace_path.resolve()}:/workspace:rw",
        ]
        if cmd.runtime == "java" and settings.sandbox_maven_m2_cache.strip():
            m2_path = Path(settings.sandbox_maven_m2_cache.strip()).resolve()
            if m2_path.exists():
                argv.extend(["-v", f"{m2_path}:/home/sandbox/.m2:ro"])
        argv.extend(["-w", "/workspace", image, *cmd.argv])
        return argv

    def run_command(self, workspace_path: Path, command_id: str) -> SandboxResult:
        settings = get_settings()
        cmd = CommandPolicy.resolve(command_id)
        docker_argv = self.build_docker_argv(workspace_path, cmd)
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                docker_argv,
                capture_output=True,
                text=True,
                timeout=settings.sandbox_timeout_seconds,
                check=False,
            )
            duration_ms = int((time.perf_counter() - start) * 1000)
            stdout = _truncate(proc.stdout)
            stderr = _truncate(proc.stderr)
            env_err = proc.returncode in (125, 126, 127) or "Cannot connect to the Docker daemon" in stderr
            return SandboxResult(
                command=" ".join(cmd.argv),
                exit_code=proc.returncode,
                stdout=stdout,
                stderr=stderr,
                duration_ms=duration_ms,
                test_summary=collect_test_summary(workspace_path),
                environment_error=env_err,
            )
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return SandboxResult(
                command=" ".join(cmd.argv),
                exit_code=124,
                stdout=_truncate((exc.stdout or "") if isinstance(exc.stdout, str) else ""),
                stderr=f"Sandbox execution timed out after {settings.sandbox_timeout_seconds}s",
                duration_ms=duration_ms,
                environment_error=True,
            )
        except FileNotFoundError as exc:
            return SandboxResult(
                command=" ".join(cmd.argv),
                exit_code=127,
                stdout="",
                stderr=f"Docker binary unavailable: {exc}",
                duration_ms=0,
                environment_error=True,
            )


class LocalSandboxRunner(SandboxRunner):
    """Subprocess runner for local dev/CI when Docker daemon is unavailable; still enforces CommandPolicy."""

    def run_command(self, workspace_path: Path, command_id: str) -> SandboxResult:
        settings = get_settings()
        cmd = CommandPolicy.resolve(command_id)
        argv = [sys.executable if (idx == 0 and arg == "python3") else arg for idx, arg in enumerate(cmd.argv)]
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                argv,
                cwd=str(workspace_path.resolve()),
                capture_output=True,
                text=True,
                timeout=settings.sandbox_timeout_seconds,
                check=False,
            )
            duration_ms = int((time.perf_counter() - start) * 1000)
            return SandboxResult(
                command=" ".join(cmd.argv),
                exit_code=proc.returncode,
                stdout=_truncate(proc.stdout),
                stderr=_truncate(proc.stderr),
                duration_ms=duration_ms,
                test_summary=collect_test_summary(workspace_path),
                environment_error=False,
            )
        except subprocess.TimeoutExpired:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return SandboxResult(
                command=" ".join(cmd.argv),
                exit_code=124,
                stdout="",
                stderr=f"Local sandbox timed out after {settings.sandbox_timeout_seconds}s",
                duration_ms=duration_ms,
                environment_error=True,
            )


def get_sandbox_runner() -> SandboxRunner:
    if get_settings().sandbox_mode.lower() == "local":
        return LocalSandboxRunner()
    return DockerSandboxRunner()
