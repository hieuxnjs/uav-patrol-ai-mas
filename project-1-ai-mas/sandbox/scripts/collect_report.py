#!/usr/bin/env python3
"""Collect JUnit XML test reports into a normalized JSON summary."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_junit_reports(report_paths: list[Path]) -> dict:
    total = 0
    failures = 0
    errors = 0
    skipped = 0
    failed_cases: list[dict] = []

    for path in report_paths:
        if not path.exists():
            continue
        tree = ET.parse(path)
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
                    text = (node.text or "").strip().splitlines()
                    failed_cases.append(
                        {
                            "test": name,
                            "category": "assertion_failure" if fail_el is not None else "runtime_error",
                            "message": node.attrib.get("message", "")[:500],
                            "relevant_stack_lines": text[:15],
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


if __name__ == "__main__":
    paths = [Path(p) for p in sys.argv[1:]]
    print(json.dumps(parse_junit_reports(paths), ensure_ascii=False, indent=2))
