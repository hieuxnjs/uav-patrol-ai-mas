# AI Multi-Agent System (AI MAS) — Project 1

Nền tảng hỗ trợ phát triển phần mềm bằng nhiều AI Agent chuyên môn hóa (`BA → Architect → Developer → QA/Repair`), điều phối bằng **LangGraph**, kiểm soát phạm vi file qua **Git diff/patch**, thực thi build/test trong **Docker Sandbox** cô lập, và bắt buộc **Human-in-the-loop** phê duyệt trước khi merge/deploy.

## Kiến trúc tổng thể

```
React + TypeScript Dashboard
        │ REST + WebSocket
        ▼
FastAPI Application (Auth, Projects, Tasks, Approvals, Usage, Audit)
        │
        ▼
LangGraph Orchestrator (State Machine, Checkpoints, Interrupts, Repair <= 3)
   ├── BA Agent         -> User Stories, Acceptance Criteria, Open Questions
   ├── Architect Agent  -> Technical Plan, allowed_files, forbidden_files, Test Plan
   ├── Developer Agent  -> Small Unified Diff/Patch (strictly within allowed_files)
   └── QA / Repair      -> Docker Sandbox Execution + Structured Test Report
        │
        ├── LLM Gateway (Gemini / Groq / OpenRouter free tiers + Ollama fallback, Cache, Token Budget)
        ├── Git + Workspace Manager (Isolated branch mas/task-<id>, base_commit check)
        └── Docker Sandbox Runner (Non-root, no --privileged, no docker.sock, network=none, allowlist)
```

## Cấu trúc thư mục

- `backend/`: FastAPI, SQLAlchemy/Alembic, LangGraph Orchestrator, Agents, LLM Gateway, Git & Docker Sandbox.
- `frontend/`: React + TypeScript Dashboard (Projects, Task Timeline, Diff Viewer, Test Report, Token Usage, Approval gates).
- `sandbox/`: `Dockerfile.java-maven`, `Dockerfile.python`, scripts chạy test và thu thập JUnit report.
- `docs/`: Tài liệu yêu cầu, kiến trúc, ADR, prompt versioned và kế hoạch đánh giá.
- `infra/`: Cấu hình PostgreSQL và monitoring.
- `scripts/`: `dev.sh` và `seed_demo_project.py` (tạo project mẫu Spring Boot / Python để chạy end-to-end).

## Cài đặt & Chạy nhanh (Quickstart)

### 1. Cấu hình môi trường
```bash
cp .env.example .env
# Điền ít nhất 1 API key miễn phí (GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY)
# hoặc chạy Ollama local (OLLAMA_BASE_URL=http://localhost:11434)
```

### 2. Chạy Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### 3. Chạy Frontend
```bash
cd frontend
npm install
npm run dev
```

### 4. Khởi tạo dữ liệu demo & kiểm thử
```bash
# Chạy unit + integration tests
cd backend && pytest

# Tạo demo project + sample Git repo
python3 scripts/seed_demo_project.py
```

### 5. Chạy với Docker Compose (PostgreSQL + Backend + Frontend)
```bash
docker compose up --build
```

## An toàn & Kiểm soát

- **Fail-closed**: Dừng khi sai schema (tối đa 1 lần retry format), vượt token/call budget, quá 3 vòng repair, patch vượt `allowed_files`, hoặc test fail.
- **No secrets leakage**: API key chỉ nằm ở backend env, không gửi về frontend, không lưu vào Git hay log.
- **Sandbox isolation**: Container không `--privileged`, không mount `/var/run/docker.sock`, `--network=none`, giới hạn CPU/RAM/PIDs/timeout và command allowlist.
