# Kiến trúc 3 Tầng: Orchestrator — Agent Communication — Prompt Optimization

> Tài liệu chuẩn hóa sự tách biệt 3 tầng trong `project-1-ai-mas/`, đảm bảo điều phối chặt chẽ bằng **LangGraph**, bàn giao không mất ngữ cảnh bằng **Pydantic Handoff**, và tối ưu prompt **offline** không làm giảm chất lượng.

---

## 1. Kiến trúc 3 Tầng

| Tầng | Thành phần trong `project-1-ai-mas` | Công nghệ / Repo tham chiếu | Trách nhiệm |
|---|---|---|---|
| **Tầng 1 — Orchestration** | `app/orchestration/{graph,nodes,routing,state}.py` + [orchestrator/AGENT.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/orchestrator/AGENT.md) + [langgraph-workflow/SKILL.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/orchestrator/skills/langgraph-workflow/SKILL.md) | `langchain-ai/langgraph`, `MetaGPT` (tham khảo vai trò) | Supervisor trung tâm: `BA -> Architect -> Developer -> Tester -> Human Approval -> Deploy`, retry `<= 3`, fail-closed |
| **Tầng 2 — Communication** | [handoff.py](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/schemas/handoff.py) + `app/communication/contracts/*.json` + [agent-communication-handoff/SKILL.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/orchestrator/skills/agent-communication-handoff/SKILL.md) | `Pydantic`, `567-labs/instructor`, `MatiasIac/SACP`, `LLMLingua` (nguyên tắc bảo toàn dữ liệu) | Truyền `AgentHandoffMessage` (`TASK_HANDOFF` / `REPAIR_REQUEST`) với `task_id`, `correlation_id`, `artifact_version`, `constraints`; **không truyền chat history** |
| **Tầng 3 — Prompt Optimization (Offline)** | `app/prompt_engineering/{datasets,evaluations}/` + [prompt-optimization-eval/SKILL.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/orchestrator/skills/prompt-optimization-eval/SKILL.md) | `gepa-ai/gepa`, `stanfordnlp/dspy`, `promptfoo`, `langfuse` | Đo 8 metric offline (`should_promote_prompt`) trước khi duyệt nâng cấp `prompt_version` |

---

## 2. Quy tắc Giảm Token An toàn khi Bàn giao (Agent Handoff)

1. **Loại bỏ dư thừa trước khi nén**: `ArchitectAgent`, `DeveloperAgent` và `QAAgent` dùng `build_ba_to_architect_handoff()`, `build_architect_to_developer_handoff()`, `build_tester_to_developer_handoff()` để chỉ truyền trường cần thiết thay cho lịch sử hội thoại.
2. **Vùng cấm nén mất mát (Lossy Compression Ban)**: Tuyệt đối không dùng kỹ thuật rút gọn từ khóa lên **JSON Schema, API contract, git diff hunk, tên biến/class, error code, `FR/US/AC/TASK` ID, hay Acceptance Criteria**.
3. **Thứ tự ưu tiên tối ưu prompt**:
   - Đánh version (`prompt_version`) trên từng `LLMRequest` → ghi nhận `LLMUsage` (`tokens`, `latency_ms`, `retry_count`).
   - Khi có dataset đủ lớn (`datasets/uav_eval_cases.jsonl`), chạy `Promptfoo` / `GEPA` **offline** và chỉ promote prompt mới nếu `should_promote_prompt()` pass (không suy giảm `schema_validity_rate`, `handoff_accuracy`, `task_success_rate`).
