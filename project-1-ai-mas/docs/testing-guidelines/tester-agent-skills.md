# Agent Tester Skill Set — Test Engineer, QA Automation & Performance Tester

> Tài liệu chuẩn hóa bộ **1 `AGENT.md` + 9 `SKILL.md`** cho Agent Tester (`QAAgent`) trong `project-1-ai-mas/backend/app/agents/tester/`, kết hợp cùng [TesterSkillService](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/services/tester_skill_service.py) và schema `bugs[]` + `recommendation` trong [qa.py](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/schemas/qa.py).

---

## 1. Cấu trúc & Nguồn Tham chiếu

| Thành phần | Nguồn tham khảo | Vai trò | Kích thước body (`len // 4`) |
|---|---|---|---|
| [AGENT.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/AGENT.md) | `qa-skills`, `qa-agent-toolkit`, `spring-boot-tools`, `grafana/k6` | Điều lệ vận hành: **không tự sửa code sản phẩm**, **không đoán PASS**, bắt buộc chứng minh bằng exit code / XML / SQL count / k6 metrics | **441 tokens** |
| [test-strategy](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/test-strategy/SKILL.md) | `petrkindlmann/qa-skills`, `YevheniiaQA/qa-agent-toolkit`, `Nitpathak/QA-test-automation-skills-agents` | Truy vết `AC-xx` → test case, phân bổ Test Pyramid 70/20/10, kiểm soát rủi ro UAV | **332 tokens** |
| [unit-integration-testing](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/unit-integration-testing/SKILL.md) | `alefiengo/spring-boot-tools`, `testcontainers-java` | JUnit 5, Mockito, `@WebMvcTest`, `@DataJpaTest`, `@Testcontainers` đúng version `pom.xml`, chạy offline sandbox | **350 tokens** |
| [api-contract-testing](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/api-contract-testing/SKILL.md) | `rest-assured`, `schemathesis`, `qa-skills` | Kiểm tra HTTP status, `ProblemDetail`, biên tọa độ WGS84/confidence, chặn Base64 | **288 tokens** |
| [concurrency-testing](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/concurrency-testing/SKILL.md) | `jaeyeopme/backend-patterns`, `testcontainers-java` | Stress test đa luồng (`CountDownLatch`), tranh chấp job video, `@Version` conflict, trùng `eventId` | **352 tokens** |
| [database-performance-testing](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/database-performance-testing/SKILL.md) | `alefiengo/spring-boot-tools`, `jaeyeopme/backend-patterns` | So sánh SQL count `10` vs `100` bản ghi qua Hibernate `Statistics`, chặn cảnh báo `HHH90003004` | **316 tokens** |
| [media-pipeline-testing](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/media-pipeline-testing/SKILL.md) | `Rendition`, `Cloud-Native-Media-Pipeline`, `AI-Agent-QA-Skills-Lab-Repo` | MinIO presigned PUT/GET, nhất quán `objectKey` trong MySQL, HLS `.m3u8` + segments, worker recovery | **318 tokens** |
| [load-performance-testing](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/load-performance-testing/SKILL.md) | `grafana/k6`, `qa-skills`, `AI-Agent-QA-Skills-Lab-Repo` | Kịch bản tải k6 cho dashboard/detection/WebSocket, ngưỡng cứng `http_req_failed < 1%`, `p(95) < 300ms` | **291 tokens** |
| [regression-testing](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/regression-testing/SKILL.md) | `Nitpathak/QA-test-automation-skills-agents`, `qa-agent-toolkit` | Chạy lại full suite sau repair, cấm xóa/disable assertion, phát hiện flaky test | **244 tokens** |
| [bug-analysis](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/tester/skills/bug-analysis/SKILL.md) | `petrkindlmann/qa-skills` (`ai-bug-triage`), `qa-agent-toolkit` | Phân loại severity (`CRITICAL..LOW`), trích nguyên nhân gốc và sinh `bugs[]` gửi lại Developer | **338 tokens** |

---

## 2. Cơ chế Tiết kiệm Token & Contract Giao tiếp LangGraph

1. **Deterministic Pass = 0 LLM Token**: Khi sandbox command (`maven_test`, `pytest`, `frontend_build`, `k6_smoke`) trả `exit_code == 0` và `failed == 0`, `QAAgent` trả `status="passed"`, `recommendation="PROCEED_TO_REVIEW"` **ngay lập tức không gọi LLM**.
2. **Fail Routing tối đa 2 Skill**: Chỉ khi test fail, [TesterSkillService](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/services/tester_skill_service.py) chọn **1 skill miền lỗi** (vd. `concurrency-testing`, `database-performance-testing`, `media-pipeline-testing`) + `bug-analysis` (~630–690 tokens) thay vì nạp cả 9 skill (~2,869 tokens).
3. **Structured Bug Handoff**: `QATestReport` trả về `bugs[]` (`bug_id`, `severity`, `category`, `description`, `reproduction_steps`, `evidence`, `suggested_area`) và `recommendation="RETURN_TO_DEVELOPER"`; [DeveloperAgent.run_repair()](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/agents/developer_agent.py) nhận tối đa 3 bug trọng tâm để vá đúng chỗ trong tối đa 3 vòng lặp.
