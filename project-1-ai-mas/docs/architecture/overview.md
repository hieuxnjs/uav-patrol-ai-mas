# Kiến trúc tổng thể AI MAS

Hệ thống triển khai theo kiến trúc **Modular Monolith** trên FastAPI kết hợp **LangGraph Orchestrator** và **Docker Sandbox Runner**:

1. **Presentation (`frontend/`)**: React + TypeScript dashboard.
2. **API Layer (`app/api/v1/`)**: REST + WebSocket endpoints. Không chứa prompt hay logic LLM.
3. **Service & Persistence (`app/services/`, `app/repositories/`, `app/models/`)**: Quản lý User, Project, Task, Artifact, Patch, TestRun, Approval, LLMUsage, AuditLog.
4. **Orchestration (`app/orchestration/`)**: LangGraph state machine quản lý node, conditional routing, checkpoint, interrupt cho Human-in-the-loop.
5. **Agents (`app/agents/`)**: BA, Architect, Developer (kèm Repair mode), QA. Giao tiếp hoàn toàn qua Pydantic schema.
6. **LLM Gateway (`app/llm/`)**: Routing theo alias (`ba`, `architect`, `developer`, `qa`), retry/fallback miễn phí, response cache và token budget enforcement.
7. **Execution (`app/git/`, `app/sandbox/`)**: Tạo workspace riêng theo nhánh `mas/task-<id>`, kiểm tra `base_commit`, áp dụng patch trong `allowed_files`, chạy lệnh allowlist trong Docker container cô lập.
