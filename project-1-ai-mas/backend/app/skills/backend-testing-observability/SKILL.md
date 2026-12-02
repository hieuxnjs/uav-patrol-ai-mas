---
name: backend-testing-observability
description: JUnit 5 slice/integration testing, concurrency & N+1 SQL count assertions, Testcontainers, and structured observability (distilled from jaeyeopme/backend-patterns and awesome-copilot).
source_repos: [jaeyeopme/backend-patterns, github/awesome-copilot]
target_agents: [Developer, QA, Repair]
load_when: language == "java" and (testing or benchmark or observability or qa_failed)
version: "1.0"
---

# Backend Testing & Observability — Compact Skill

## 1. Test Pyramid for MAS Verification (Offline Sandbox Safe)
Remember `ai-mas` runs `mvn test` in `--network=none` Docker sandbox:
- **Unit & Slice Tests (Fast, always runnable)**:
  - Service state-machine & geofence rule tests with JUnit 5 + AssertJ + Mockito.
  - `@WebMvcTest` for validation (`400`), `ProblemDetail` (`409`/`404`), and auth guards.
  - `@DataJpaTest` (H2/MySQL-mode or Testcontainers when Docker socket enabled) for queries & `@Version` conflict.
- **Proof Tests for Critical Defects**:
  - **Concurrency proof**: `ExecutorService` + `CountDownLatch(N)` asserting exactly 1 winner or 0 lost updates / 0 duplicate detections.
  - **N+1 proof**: Enable `spring.jpa.properties.hibernate.generate_statistics=true` in test and assert `statistics.getPrepareStatementCount() <= expectedMax`.

## 2. Observability & Health Check
- Expose `/health` (or Actuator `/actuator/health`) returning `200 OK` only when DB connection is healthy — required by `DeployService` post-deploy check.
- Log structured fields (`missionId`, `uavId`, `eventId`, `traceId`) without logging secrets, tokens, or raw Base64 media.
- Expose key counters/timers via Micrometer if enabled (`uav.detections.ingested`, `uav.alerts.triggered`, `media.jobs.failed`).
