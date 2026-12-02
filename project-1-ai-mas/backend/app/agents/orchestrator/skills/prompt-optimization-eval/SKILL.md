---
name: prompt-optimization-eval
description: Offline Reflective Prompt Optimization (GEPA/DSPy), regression testing (Promptfoo), and versioned observability (Langfuse) (distilled from gepa-ai/gepa, stanfordnlp/dspy, langfuse, promptfoo).
source_repos: [gepa-ai/gepa, stanfordnlp/dspy, langfuse/langfuse, promptfoo/promptfoo]
layer: prompt_engineering
version: "1.0"
---

# Prompt Optimization & Evaluation — Compact Skill

## 1. Strict Offline Evolution Loop (Never Auto-Mutate Production)
1. **Baseline Version**: Tag every call with `prompt_version` (e.g., `ba-v2`, `architect-v2`, `developer-v2`, `qa-v2`).
2. **Dataset & Trace Capture**: Collect real UAV Patrol tasks + failures (`datasets/*.jsonl`) and token/latency traces.
3. **Candidate Generation (GEPA / DSPy)**: Generate candidate prompt instructions offline from execution feedback & validation errors.
4. **Regression Gate (Promptfoo)**: Run candidate vs baseline across all 8 metrics before promotion.
5. **Human Review & Promote**: Promote only if quality improves without raising handoff/code errors; persist versioned prompt.

## 2. Eight Mandatory Evaluation Metrics
| Metric | Target Direction |
|---|---|
| `Task Success Rate` | Maximize end-to-end pass rate |
| `Schema Validity` | `>= 98%` first-try valid JSON |
| `Requirement Coverage` | 100% `FR/AC` addressed |
| `Handoff Accuracy` | 0 missing contract fields across `BA->Arch->Dev->QA` |
| `Token Usage` | Within `task_max_total_tokens = 18000` (never sacrifice accuracy for fewer tokens) |
| `Latency` | Track p50/p95 per agent |
| `Retry Rate` | Minimize `SchemaRepair` & `Repair` loops |
| `Error / Hallucination Rate` | 0 invented files, secrets, or unverified `PASS` |
