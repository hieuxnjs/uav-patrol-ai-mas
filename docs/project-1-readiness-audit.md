# Báo cáo Kiểm tra Độ sẵn sàng của Project 1 (`project-1-ai-mas`) so với Tài liệu PDF

> Kiểm tra trực tiếp trên mã nguồn hiện tại của `project-1-ai-mas/` đối chiếu với **PDF 1 (Tổng quan nhóm)** và **PDF 2 (Thiết kế bản đồ 2D & mô phỏng 3D)**.

---

## 1. Những phần Project 1 ĐÃ đáp ứng & ĐÃ hoàn thiện

| Hạng mục theo PDF | Trạng thái trong `project-1-ai-mas` | Minh chứng mã nguồn |
|---|---|---|
| **4 Agent tối thiểu + Orchestrator** (`BA`, `Architect`, `Developer`, `QA`) | **Đạt** | `backend/app/orchestration/graph.py`, `nodes.py`, `backend/app/agents/{ba,architect,developer,qa}_agent.py` |
| **JSON có cấu trúc theo schema + retry giới hạn** | **Đạt** | `BaseAgent.invoke_structured()` trong `base.py` (validate Pydantic + retry format tối đa 1 lần) |
| **Developer chỉ tạo patch/diff trong phạm vi được duyệt** | **Đạt** | `PatchService.validate_scope()` & `apply_patch()` trong `git/patch_service.py` kiểm tra `allowed_files`, `forbidden_files`, `base_commit`, chặn `.env`/secrets |
| **Vòng sửa lỗi tự động tối đa 3 lần (`QA -> Repair`)** | **Đạt** | `nodes.py` (`max_repairs = min(3, ...)`), `routing.py`, đã pass integration test `test_e2e_repair_loop_succeeds_and_max_3_fails_closed` |
| **Docker Sandbox cô lập (Java + Python + Node/FE)** | **Đã nâng cấp** | `DockerSandboxRunner` (`--network=none`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, CPU/RAM/PIDs/timeout), `CommandPolicy` hỗ trợ `maven_test`, `maven_compile`, `pytest`, `frontend_typecheck`, `frontend_build`, `frontend_test`, `playwright_smoke`; hỗ trợ mount `.m2` cache `:ro` cho Java offline; thêm `sandbox/Dockerfile.node` |
| **Human-in-the-loop Gate (`Approve / Reject`), AI không tự deploy** | **Đạt** | 3 interrupt gates (`ba_confirm`, `design_approve`, `human_approval`); `deploy_demo()` chặn fail-closed nếu `approval_status != "approved"` |
| **Deploy + `/health` check + Rollback tự động** | **Đã bổ sung** | `DeployService` (`backend/app/services/deploy_service.py`) nối vào `deploy_demo()`: hỗ trợ `docker compose up -d --build`, poll `health_url`, và tự động rollback về `base_commit` nếu `/health` fail |
| **LLM Gateway đa nhà cung cấp miễn phí + GitHub Models + Token Budget** | **Đã bổ sung** | Hỗ trợ `gemini`, `github` (`GitHubModelsProvider`), `groq`, `openrouter`, `ollama`, cache kết quả, `task_max_llm_calls = 12` & `task_max_total_tokens = 18000`, redact API key |
| **FE UI/UX Skills tối ưu token (Leaflet/OSM + React + Tailwind + shadcn/ui)** | **Đã nối runtime** | `DesignSystemService` (`backend/app/services/design_system_service.py`) nạp điều kiện 4 `SKILL.md` (0 token FE khi chạy task backend), trả `ui_spec` trong `ArchitectureOutput`, nâng `developer_fe_max_output_tokens = 2400` cho diff React |
| **API prefix `/mas/v1` cho Dashboard thống nhất** | **Đã bổ sung** | `backend/app/main.py` mount song song `/api/v1` và `/mas/v1` |

**Kết quả kiểm thử thực tế sau điều chỉnh**:
- Backend `pytest`: **18/18 tests passed** (`test_workflow_e2e.py`, `test_agent_contracts.py`, `test_llm_gateway.py`, `test_security_and_patch.py`, `test_project1_upgrades.py`).
- Frontend `npm run build` (`tsc -b && vite build`): **Build thành công** (`42 modules transformed`).

---

## 2. Những việc còn lại trước khi bấm nút sinh Project 2 (Môi trường & Vận hành)

1. **Build các Docker Sandbox images trên máy host**:
   - Chạy `docker build` cho `sandbox/Dockerfile.java-maven` (`ai-mas-sandbox-java:latest`), `sandbox/Dockerfile.python` (`ai-mas-sandbox-python:latest`), và `sandbox/Dockerfile.node` (`ai-mas-sandbox-node:latest`).
   - Với `Spring Boot` (Project 2), nên pre-warm cache `.m2` trên máy host rồi trỏ `SANDBOX_MAVEN_M2_CACHE=/path/to/.m2` trong `.env` để `mvn test` chạy ổn định dưới chế độ `--network=none`.
2. **Điền API key thật trong `project-1-ai-mas/.env`** (không commit lên Git):
   - Tối thiểu 1 trong các key: `GEMINI_API_KEY`, `GITHUB_MODELS_TOKEN`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, hoặc chạy `ollama` local.
3. **Nâng cấp checkpointer khi chạy nhiều ngày (Khuyến nghị)**:
   - `OrchestratorRuntime` (`backend/app/services/task_service.py`) hiện dùng `MemorySaver()` kèm rehydrate từ `Task.state_json`. Khi demo dài hạn có restart container, cân nhắc chuyển sang `SqliteSaver`/`PostgresSaver`.
4. **Chạy Benchmark so sánh `1-Agent vs MAS` (PDF 1 Mục 7 & Tuần 6)**:
   - Sau khi nạp key thật, chạy thử trên cùng bộ yêu cầu mẫu (3–5 lần/tác vụ) để ghi nhận số liệu: tỷ lệ test pass, số vòng sửa, thời gian và chi phí token.
5. **Chốt Interface Contract của 2 AI Model từ thành viên nhóm**:
   - Điền/chốt giao thức video (`RTSP`/`WebRTC`/`UDP`) của **AI Model 1** và payload detection của **AI Model 2** trong `project-2-uav-patrol/contracts/ai-models-and-api-contracts.md` trước khi giao cho Project 1 sinh code tích hợp vào Project 2.
