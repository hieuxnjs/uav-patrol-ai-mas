# Kiến trúc Tích hợp FE UI/UX Design Skill & Lộ trình Triển khai (Dựa trên Repo `ai-mas`)

> Tài liệu này đối chiếu trực tiếp với mã nguồn hiện tại của **Project 1 – AI MAS** (`backend/app/...`, `sandbox/...`) để xác định chính xác các phần cần xây dựng thêm cho năng lực **UI Design + React Code Generation + Visual QA** (hướng tới Project 2 – UAV Patrol), đồng thời đảm bảo tuân thủ ngân sách token free-tier (`task_max_total_tokens = 18000`).

---

## 1. Hiện trạng Repo `ai-mas` & Khoảng trống cần bổ sung (Gap Analysis)

| Thành phần hiện có trong `ai-mas` | Trạng thái hiện tại | Phần cần bổ sung cho FE Agent |
|---|---|---|
| **Agent Pipeline** (`backend/app/agents/`) | Đã có 4 Agent: `BAAgent`, `ArchitectAgent`, `DeveloperAgent` (+ `run_repair`), `QAAgent`. | **Giữ nguyên 4 Agent** (không thêm Agent thứ 5 để tránh tăng `task_max_llm_calls = 12`). Gắn **UI Design Capability** vào `ArchitectAgent`, **FE Codegen Skill** vào `DeveloperAgent`, **Visual Review Skill** vào `QAAgent`/`Repair`. |
| **Skill Loader** | Chưa có thư mục `skills/` hay loader trong `backend/app/`. | Thêm `backend/app/skills/<skill>/SKILL.md` (cùng gói `app*` trong `backend/pyproject.toml`) và `SkillLoader` + `DesignSystemService`. |
| **Schema đầu ra** (`backend/app/schemas/architecture.py`) | `ArchitectureOutput` chỉ có `design_summary`, `impacted_components`, `allowed_files`, `api_changes`, `data_changes`, `implementation_steps`, `test_plan`. | Thêm field optional `ui_spec: UIDesignSpec \| None = None` để `ArchitectAgent` trả JSON thiết kế giao diện có cấu trúc. |
| **Developer Output Budget** (`developer_agent.py`) | `max_output_tokens = 1500`; `_collect_allowed_file_contents()` đọc tối đa `allowed_files[:8]`, `end_line=220`. | Với FE multi-component, tách task theo từng nhóm file (`<= 5` file) hoặc nâng output cap riêng cho FE task (xem Mục 4) + nén file context. |
| **Sandbox & CommandPolicy** (`command_policy.py`) | Chỉ allowlist `maven_test`, `maven_compile`, `pytest` (`java` / `python`). | **Điểm nghẽn chính**: chưa có Node/TypeScript/Playwright runner. Cần bổ sung `frontend_typecheck`, `frontend_build`, `playwright_smoke` và `sandbox/Dockerfile.node`. |
| **QA Report** (`qa_agent.py`, `schemas/qa.py`) | Đọc JUnit/pytest XML; pass nếu `exit_code == 0 and failed == 0` (0 token LLM). | Giữ cơ chế **deterministic pass = 0 LLM call**; bổ sung parser cho kết quả Vite/TS + Playwright JSON report (`UI-01..UI-07`). |

> **Lưu ý cấu trúc thư mục**: Trong `backend/pyproject.toml`, setuptools chỉ đóng gói `include = ["app*"]`. Do đó, các skill runtime được đặt tại `backend/app/skills/` (tương đương `backend/agents/skills/` trong đề xuất ban đầu) để `app.services.design_system_service` nạp trực tiếp không cần path ngoài package.

---

## 2. Chi tiết Các phần Cần xây dựng theo Từng Module

### 2.1 Lớp Skill & Design System Service (Deterministic Lookup)
- **Tạo mới**: `backend/app/services/design_system_service.py`
  - **Cơ chế lấy cảm hứng từ `nextlevelbuilder/ui-ux-pro-max-skill`**: Thay vì nhồi hàng nghìn dòng CSV (`styles.csv`, `colors.csv`, `typography.csv`, `ux-guidelines.csv`) vào prompt LLM, service thực hiện **tra cứu cục bộ (BM25 / rule-based lookup)** bằng Python thuần trước khi gọi LLM:
    1. `detect_ui_task(user_request, project_context)` → Trả về `True` nếu `language/framework` là `typescript/react` hoặc prompt có từ khóa giao diện (`page`, `dashboard`, `ui`, `monitor`, `sidebar`, `map`, `chart`, `giao diện`).
    2. `resolve_preset(page_name, domain="uav-patrol")` → Đọc profile chuẩn từ [uav-command-center-tokens.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/docs/design-system/uav-command-center-tokens.md), trả về compact `design_system` dict (~90 tokens) cho `ArchitectAgent`.
    3. `load_skill(skill_name, max_chars=2400)` → Đọc nội dung thân Markdown (bỏ phần tham khảo dài nếu cần) từ `backend/app/skills/<skill_name>/SKILL.md`.
- **Skill files đã triển khai (tối ưu token)**:
  - [ui-ux-pro-max/SKILL.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/ui-ux-pro-max/SKILL.md) (~636 tokens body-only, `len//4`) → nạp cho `ArchitectAgent`.
  - [frontend-design/SKILL.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/frontend-design/SKILL.md) (~473 tokens body-only) → nạp cho `DeveloperAgent`.
  - [tailwind-design-system/SKILL.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/tailwind-design-system/SKILL.md) (~492 tokens body-only) → nạp cho `DeveloperAgent`.
  - [web-design-reviewer/SKILL.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/web-design-reviewer/SKILL.md) (~460 tokens body-only) → nạp cho `QAAgent` (chỉ khi fail) & `DeveloperAgent.run_repair`.

### 2.2 Mở rộng `ArchitectAgent` & `ArchitectureOutput`
- **File cần sửa**:
  - `backend/app/schemas/architecture.py`: Bổ sung `UIDesignSpec(BaseModel)` (optional field `ui_spec: UIDesignSpec | None = None`) gồm `page`, `design_system`, `layout`, `components`, `states_required`, `libraries`, `responsive`, `accessibility`.
  - `backend/app/agents/architect_agent.py`:
    - Khi `detect_ui_task == True`: gắn phần thân compact của `ui-ux-pro-max/SKILL.md` + preset từ `DesignSystemService` vào prompt, đồng thời lọc `file_tree` ưu tiên `src/` (`pages/`, `components/`, `hooks/`, `services/`, `types/`) để không lãng phí slot trong `file_tree[:100]` cho `node_modules/` hay `dist/`.
    - Khi `detect_ui_task == False` (task backend Java/Python thuần): **0 token FE skill được nạp**.

### 2.3 Mở rộng `DeveloperAgent` (React + Tailwind + shadcn/ui + ECharts + MapLibre)
- **File cần sửa**: `backend/app/agents/developer_agent.py`
  - Nhận thêm `ui_spec` từ `architecture_artifact.get("ui_spec")`.
  - Khi `ui_spec` tồn tại:
    - Nạp `frontend-design/SKILL.md` + `tailwind-design-system/SKILL.md` (tổng ~965 tokens khi strip frontmatter).
    - Nén `file_contents`: với các file nền (`package.json`, `index.css`, `types/index.ts`, `api.ts`) chỉ trích xuất **imports + exported types/signatures** hoặc tối đa 120 dòng đầu thay vì `end_line=220` cho mọi file, dành ngân sách token cho file component đích.
    - Nhúng nguyên `ui_spec` JSON (~150 tokens) thay cho toàn bộ `ba_artifact` dài.
  - **Khuyến nghị chia nhỏ task cho Frontend**: Với `max_output_tokens = 1500` hiện tại, 1 unified diff chỉ đủ sinh gọn 1–2 React components (~150–250 dòng TSX). Để xây dựng trọn trang `LiveMonitoring` gồm 5 component (`UavStatusCard`, `LiveVideoPanel`, `PatrolMap`, `DetectionEventList`, `AlertPanel`):
    - **Phương án A (tối ưu với codebase hiện tại)**: Chia thành 2–3 task nhỏ tuần tự trong MAS (Task 1: Layout shell + `UavStatusCard` + `AlertPanel`; Task 2: `LiveVideoPanel` + `DetectionEventList`; Task 3: `PatrolMap` + ghép vào `LiveMonitoringPage`).
    - **Phương án B (nâng cấp `DeveloperAgent`)**: Thêm mode `fe_codegen` nâng `Developer` `max_output_tokens` lên `2500–3000` (chỉ áp dụng khi provider là Gemini/Groq cho phép output dài, vẫn giữ tổng task trong `18000` tokens).

### 2.4 Mở rộng `CommandPolicy`, `DockerSandbox` & `QAAgent` (Visual & Build QA)
- **File cần sửa / tạo mới**:
  - `backend/app/sandbox/command_policy.py`: Bổ sung các `command_id` an toàn (allowlist tĩnh, không cho LLM truyền shell string tùy ý, tuân thủ `ADR-003`):
    - `"frontend_typecheck"`: `["npm", "run", "typecheck"]` (hoặc `npx tsc --noEmit`)
    - `"frontend_build"`: `["npm", "run", "build"]`
    - `"playwright_smoke"`: `["npx", "playwright", "test", "--reporter=json"]`
    - Cập nhật `infer_command_id(language, requested_id)`: hỗ trợ `"typescript"` / `"react"` → chạy chuỗi kiểm tra frontend (`typecheck && build`, và chạy Playwright nếu có config).
  - `sandbox/Dockerfile.node` (mới): Image Node 20 + Chromium headless (Playwright) chạy non-root, `--network=none` (chỉ hit `127.0.0.1` Vite preview server bên trong container).
  - `sandbox/scripts/collect_report.py`: Parse thêm Playwright JSON output (`total`, `passed`, `failed`, `failures[]` kèm screenshot path hoặc console/a11y failure summary).
  - `backend/app/agents/qa_agent.py`:
    - Nếu `frontend_build` + `playwright_smoke` exit `0` và `failed == 0` → **Trả `passed` ngay không gọi LLM (0 tokens)**.
    - Nếu fail → nạp `web-design-reviewer/SKILL.md` (~460 tokens) + `extract_error_excerpt()` (giới hạn 40 dòng) + danh sách mã lỗi `UI-01..UI-07` để phân loại và sinh `repair_hint` cho `DeveloperAgent.run_repair()`.

### 2.5 Luồng Orchestration (`backend/app/orchestration/`)
- **File tham chiếu**: `backend/app/orchestration/nodes.py`, `backend/app/orchestration/state.py`
  - Không cần thêm node mới vào `workflow.mmd` (`validate_input -> run_ba -> run_architect -> wait_arch_approval -> run_developer -> run_qa -> human_approval`).
  - Trong `OrchestratorNodes.run_architect`, `run_developer`, `run_qa`: truyền flag `is_frontend = DesignSystemService.is_frontend_task(state)` và đảm bảo `ui_spec` được lưu trong `architecture_result` để truyền sang `DeveloperAgent`.
  - Tạo workflow phụ (tùy chọn cho script tự động hóa bên ngoài graph): `backend/app/workflows/ui_generation_workflow.py` để chạy batch kiểm thử nhiều màn hình UAV Patrol (`Overview`, `LiveMonitoring`, `AlertCenter`...).

---

## 3. Chiến lược Tối ưu Token (Tương thích `ADR-002` & `AGENT_TOKEN_BUDGETS`)

Trong `backend/app/llm/token_budget.py`, hệ thống áp dụng giới hạn cứng:
- `task_max_llm_calls = 12`
- `task_max_total_tokens = 18000`
- `AGENT_TOKEN_BUDGETS`: `BA (3000/900)`, `Architect (4000/1200)`, `Developer (6000/1500)`, `Repair (3500/1000)`, `QA (2500/700)`.

### 5 Kỹ thuật Tiết kiệm Token Bắt buộc

1. **Task-Domain Gating (Nạp theo điều kiện)**:
   - Không bao giờ nhồi FE skill vào system prompt mặc định (`BaseAgent.build_system_prompt()`). Chỉ nạp khi `is_frontend_task == True`. Tiết kiệm **100% (~2,061 tokens tổng 4 skill)** cho mọi task backend.
2. **Progressive Disclosure 3 tầng**:
   - *Tầng 1 (Router/Metadata)*: Chỉ ~40 tokens (`name`, `load_when`).
   - *Tầng 2 (Compact `SKILL.md`)*: Mỗi file được chắt lọc dạng bảng & checklist chỉ **460–636 tokens** (body-only theo `estimate_tokens = len//4`, thay vì hàng nghìn tokens từ repo gốc).
   - *Tầng 3 (Reference on-demand)*: Tài liệu chi tiết màn hình trong `docs/component-specifications/` chỉ do con người đọc hoặc nạp đúng section theo tên `page`, không nạp toàn bộ file vào LLM.
3. **Deterministic Pre-Lookup (`DesignSystemService`)**:
   - Thay thế `scripts/search.py` + các file CSV của `ui-ux-pro-max-skill` bằng hàm Python tra cứu trực tiếp trong bộ nhớ. Tiết kiệm **~2,000–3,000 tokens** reasoning màu sắc/font chữ ở `ArchitectAgent`.
4. **Handoff qua `ui_spec` JSON nén**:
   - `DeveloperAgent` nhận `ui_spec` (~150 tokens) thay vì lịch sử hội thoại hay prose dài của `BA` + `Architect`.
5. **Context Slicing thông minh cho FE Repo**:
   - Lọc bỏ `node_modules/`, `dist/`, `.tsbuildinfo`, `package-lock.json` khỏi `file_tree` gửi cho `ArchitectAgent`.
   - Với `DeveloperAgent.run_repair()`, chỉ gửi `qa_report` rút gọn + `Check ID` (`UI-01..UI-07`) + hunk lỗi thay vì toàn bộ DOM snapshot hay log Playwright.

### Bảng Dự toán Token cho 1 Task FE Chuẩn (có 1 vòng Repair)

| Bước trong Workflow | Skill được nạp | Token Input dự kiến | Token Output dự kiến | Giới hạn `AGENT_TOKEN_BUDGETS` |
|---|---|---|---|---|
| `BAAgent` | Không | ~1,600 | ~650 | `3000 / 900` (Đạt) |
| `ArchitectAgent` | `ui-ux-pro-max` (~636 tok) | ~2,750 | ~950 | `4000 / 1200` (Đạt) |
| `DeveloperAgent` | `frontend-design` + `tailwind-design-system` (~965 tok) | ~4,500 | ~1,400 | `6000 / 1500` (Đạt) |
| `QAAgent` (nếu fail) | `web-design-reviewer` (~460 tok) | ~1,850 | ~450 | `2500 / 700` (Đạt) |
| `Repair` (1 lần) | `web-design-reviewer` (~460 tok) | ~2,750 | ~900 | `3500 / 1000` (Đạt) |
| **Tổng cộng (có 1 repair)** | — | **~13,450** | **~4,350** | **~17,800 / 18,000 max** (Sát trần khi có repair; nếu QA pass ngay chỉ tốn **~11,850** tokens!) |

---

## 4. Thứ tự Triển khai Đề xuất

1. **Giai đoạn 1 (Đã hoàn tất tài liệu & Skill)**: Bộ 4 `SKILL.md` tối ưu token + 3 bộ doc chuẩn trong `docs/`.
2. **Giai đoạn 2 (Backend Wiring tối thiểu)**: Tạo `DesignSystemService` + thêm `ui_spec` vào `ArchitectureOutput` + nối vào `ArchitectAgent` & `DeveloperAgent`.
3. **Giai đoạn 3 (FE Sandbox & Visual QA)**: Thêm `sandbox/Dockerfile.node`, `frontend_typecheck`/`frontend_build`/`playwright_smoke` vào `CommandPolicy`, và parser Playwright vào `QAAgent`.
4. **Giai đoạn 4 (Pilot Test)**: Chạy thử yêu cầu tạo trang `LiveMonitoring` cho UAV Patrol và chấm điểm theo 4 tiêu chí trong [uav-patrol-screens-and-libraries.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/docs/component-specifications/uav-patrol-screens-and-libraries.md).
