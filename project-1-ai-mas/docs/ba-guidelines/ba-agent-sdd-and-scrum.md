# Agent BA (Agile Scrum + Requirements Engineering + SDD)

> Tài liệu chuẩn hóa bộ **1 `AGENT.md` + 2 `prompts/` + 8 `SKILL.md` (5 P0 + 3 P1) + 4 `schemas/*.json`** cho `BAAgent` trong `project-1-ai-mas/backend/app/agents/ba/`, tối ưu token theo `AGENT_TOKEN_BUDGETS["BA"]` (`input_target=3000`, `output_max=900`).

---

## 1. Cấu trúc & Nguồn Tham chiếu

| Thành phần | Nguồn tham khảo | Vai trò | Kích thước body (`len // 4`) |
|---|---|---|---|
| [AGENT.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/AGENT.md) | `karthikrshet/aiskills`, `kk-agent/skill.md`, `DYAI2025/gpt-sw-dev-skills`, `edhahn/agent-skills` | Điều lệ vai trò: sở hữu **WHAT & WHY**, cấm thiết kế class/DB/broker/code; bắt buộc `NEEDS_CLARIFICATION` khi thiếu thông tin | **373 tokens** |
| [prompts/system.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/prompts/system.md) | Nội bộ | System prompt tối giản thay thế prompt dài nguyên khối | **100 tokens** |
| [prompts/analysis.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/prompts/analysis.md) | Nội bộ | Quy tắc SDD + chuẩn ID thống nhất (`FR-xxx`, `NFR-xxx`, `US-xx`, `UC-xx`, `AC-xx`, `TASK-xxx`) | **126 tokens** |

### Bộ 8 Skills (`skills/`)

| Ưu tiên | Skill | Nguồn | Nhiệm vụ chính | Body tokens |
|---|---|---|---|---|
| **P0** | [requirement-elicitation](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/requirement-elicitation/SKILL.md) | `karthikrshet/aiskills`, `kk-agent/skill.md` | Quét 5 chiều mơ hồ, đặt tối đa 3–5 câu hỏi làm rõ | **281 tokens** |
| **P0** | [requirement-analysis](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/requirement-analysis/SKILL.md) | `karthikrshet/aiskills`, `gpt-sw-dev-skills`, `edhahn/agent-skills` | Phân loại `FR`, `NFR` (idempotency, pagination, object storage, realtime, audit), business rules | **263 tokens** |
| **P0** | [user-story-use-case](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/user-story-use-case/SKILL.md) | `kk-agent/skill.md`, `karthikrshet/aiskills` | Tạo `User Story`, `Use Case` (main/exception flow), Given-When-Then `AC` | **264 tokens** |
| **P0** | [requirement-validation](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/requirement-validation/SKILL.md) | `karthikrshet/aiskills`, `agent-skills-public` | Kiểm tra 5 tiêu chí: rõ ràng, nhất quán, khả thi, kiểm thử được, không trùng lặp | **247 tokens** |
| **P0** | [backlog-management](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/backlog-management/SKILL.md) | `karthikrshet/aiskills`, `kk-agent/skill.md`, `microsoft/skills` | Chia Epic → Story → Task nhỏ (`<= 5` file), gắn priority & `depends_on` | **191 tokens** |
| **P1** | [requirement-traceability](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/requirement-traceability/SKILL.md) | `kk-agent/skill.md`, `agent-skills-public` | Ma trận truy vết `FR/NFR -> US -> UC -> TASK -> TC` | **207 tokens** |
| **P1** | [sprint-planning](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/sprint-planning/SKILL.md) | `gpt-sw-dev-skills`, `agent-engineering-handbook` | Xác định Sprint Goal, phạm vi Sprint và Definition of Done | **218 tokens** |
| **P1** | [change-impact-analysis](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/ba/skills/change-impact-analysis/SKILL.md) | `edhahn/agent-skills`, `agent-skills-public` | Đánh giá tác động khi thay đổi yêu cầu / contract AI Model | **213 tokens** |

---

## 2. Cơ chế Chọn Skill & Chuẩn Dữ liệu (`schemas/` + `BASkillService`)

- **Routing tối đa 2 skill (`BASkillService`)**:
  - Yêu cầu mơ hồ / ngắn → `requirement-elicitation` + `requirement-validation` (**528 tokens**).
  - Yêu cầu phân tích chuẩn SDD → `requirement-analysis` + `user-story-use-case` (**527 tokens**).
  - Yêu cầu lập kế hoạch / backlog → `backlog-management` + `sprint-planning` (**409 tokens**).
  - Yêu cầu thay đổi phạm vi → `change-impact-analysis` + `requirement-traceability` (**420 tokens**).
- **4 JSON Schemas tham chiếu** tại `backend/app/agents/ba/schemas/`:
  - `requirements.schema.json`, `user-story.schema.json`, `use-case.schema.json`, `backlog.schema.json` — đồng bộ 1:1 với [BAOutput](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/schemas/ba.py).
- **Human Confirmation Gate trong LangGraph**: `run_ba` luôn dừng tại `wait_user_ba` (`WAITING_REQUIREMENT_CONFIRMATION`); nếu `status == "NEEDS_CLARIFICATION"` và người dùng bổ sung `clarifications`, graph tự lặp lại `run_ba` trước khi chuyển sang `ArchitectAgent`.
