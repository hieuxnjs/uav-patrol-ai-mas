# Backend Engineering Skill Set (Spring Boot + Concurrency + Media Pipeline)

> Bộ **7 Backend Skills** được lưu tại `project-1-ai-mas/backend/app/skills/` (cùng package `app*` trong `pyproject.toml`), chắt lọc từ 10 repository tham khảo để `ArchitectAgent`, `DeveloperAgent` và `QAAgent` sinh code Backend chuẩn cho **Project 2 – UAV Patrol** mà không vượt trần token (`task_max_total_tokens = 18000`).

---

## 1. Danh sách 7 Backend Skills & Kích thước Token (đo bằng `len(body) // 4`)

| Skill | Repo tham khảo chính | Trọng tâm kỹ thuật | Kích thước body |
|---|---|---|---|
| [spring-boot-engineering](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/spring-boot-engineering/SKILL.md) | `github/awesome-copilot` (`java-springboot`) | Layered `Controller/Service/Repository`, `@Valid`, `ProblemDetail`, BOM, không tự nâng version hay thêm infra ngầm | **398 tokens** |
| [concurrency-control](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/concurrency-control/SKILL.md) | `jaeyeopme/backend-patterns`, `redisson/redisson`, `KostasVam/distributed-lock` | Bảng chẩn đoán race condition: `@Version`, unique constraint idempotency, atomic DB job claim, Redis lease lock (chỉ khi đa instance) | **448 tokens** |
| [jpa-query-performance](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/jpa-query-performance/SKILL.md) | `alefiengo/spring-boot-tools`, `jaeyeopme/backend-patterns` | DTO Projection, `@EntityGraph`, `JOIN FETCH`, `@BatchSize`, tránh `HHH90003004`, chứng minh số lượng SQL trước/sau | **439 tokens** |
| [media-ingestion-storage](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/media-ingestion-storage/SKILL.md) | `aayushkdev/rendition`, `Cloud-Native-Media-Pipeline`, `video-ingestion-platform` | **Cấm Base64 JSON**: Presigned PUT trực tiếp lên MinIO/S3, Spring Boot giữ metadata + ACL, tách `raw`/`annotated`/`thumbnail`, chunked upload | **393 tokens** |
| [video-processing-streaming](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/video-processing-streaming/SKILL.md) | `bytecast-streaming`, `aayushkdev/rendition` | Tách FFmpeg ra khỏi API thread, worker probe + transcode HLS (`.m3u8` + segments), atomic job claim & stale lease recovery | **349 tokens** |
| [async-messaging-reliability](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/async-messaging-reliability/SKILL.md) | `spring-distributed-system-patterns`, `aayushkdev/rendition` | Transactional Outbox chống mất event dual-write, idempotent consumer theo `eventId`, retry + DLQ, Resilience4j timeout/circuit breaker | **341 tokens** |
| [backend-testing-observability](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/skills/backend-testing-observability/SKILL.md) | `jaeyeopme/backend-patterns`, `github/awesome-copilot` | JUnit 5 slice test (`@WebMvcTest`, `@DataJpaTest`), stress test `CountDownLatch`, assert Hibernate `Statistics`, `/health` check | **325 tokens** |

---

## 2. Cơ chế Chọn Skill Thông minh (Max 2 Skills / Lần gọi LLM)

[BackendSkillService](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-1-ai-mas/backend/app/services/backend_skill_service.py) tuyệt đối **không** nạp cả 7 skill cùng lúc (nếu nạp hết sẽ tốn ~2,700 tokens/call). Thay vào đó:

1. **Task-Domain Gating**: Chỉ kích hoạt khi `language` là `java`/`kotlin`, `framework` là `spring-boot`, hoặc `file_tree` có `.java` / `pom.xml` (0 token backend cho task React/Python).
2. **Routing tối đa 2 skill (`max_skills=2`)**:
   - *"Sửa API lấy danh sách detections đang bị chậm / N+1 / pagination"* → `spring-boot-engineering` + `jpa-query-performance` (**837 tokens**).
   - *"Sửa lỗi hai Worker xử lý cùng video / race condition / outbox"* → `concurrency-control` + `async-messaging-reliability` (**789 tokens**).
   - *"Tối ưu truyền video lên Dashboard / MinIO / FFmpeg / HLS"* → `media-ingestion-storage` + `video-processing-streaming` (**742 tokens**).
   - *"QA fail / Repair loop"* → `backend-testing-observability` + 1 skill chuyên biệt theo log lỗi (**~700–770 tokens**).

---

## 3. Lộ trình Áp dụng vào Project 2 (Theo Khuyến nghị Thực nghiệm)

- **Giai đoạn 1 (Bắt buộc trước)**: `spring-boot-engineering` + `jpa-query-performance` + `concurrency-control` (CRUD Mission, State Machine, Detection/Alert idempotency, Pagination Dashboard).
- **Giai đoạn 2 (Media Pipeline)**: `media-ingestion-storage` (MinIO presigned URL cho ảnh snapshot) → sau đó mới mở rộng `video-processing-streaming` (FFmpeg + HLS).
- **Giai đoạn 3 (Độ tin cậy & Benchmark)**: `async-messaging-reliability` (Outbox) + `backend-testing-observability` (Testcontainers, stress test, đo SQL query count).
