---
name: spring-boot-engineering
description: Baseline Spring Boot layered conventions, validation, ProblemDetail errors, and BOM discipline (distilled from github/awesome-copilot java-springboot).
source_repo: github/awesome-copilot (java-springboot)
target_agents: [Architect, Developer]
load_when: language == "java" and framework == "spring-boot"
version: "1.0"
---

# Spring Boot Engineering — Compact Skill

## 1. Detect Before Coding (Never Assume)
- Inspect `pom.xml` first: verify Java version (`21`), Spring Boot starter family, and BOM-managed dependencies.
- **No implicit upgrades** (never bump Boot/Java versions or add Kafka/Redis/MinIO starters unless specified in `architecture_artifact`).

## 2. Layered Architecture (UAV Patrol Backend)
| Layer | Responsibility | Rules |
|---|---|---|
| `Controller` (`@RestController`) | HTTP binding, `@Valid` DTOs, status codes | Thin; zero business logic or raw Entity exposure |
| `Service` (`@Service`) | State transitions, safety checks, `@Transactional` boundaries | Validate UAV command preconditions (`IDLE->PATROLLING->WARNING->HOLD->COMPLETED/STOPPED`) |
| `Repository` (`JpaRepository`) | Data access, projections, `@EntityGraph` | Keep SQL/JPQL concise; avoid `EAGER` fetch on collections |
| `DTO / Mapper` | Request/Response contracts (`record` or immutable DTO) | Never serialize JPA entities directly (prevents lazy-load & leak bugs) |

## 3. Error Handling, Validation & Safety
- Annotate inputs with Jakarta Validation (`@NotBlank`, `@NotNull`, `@Min/@Max` for lat/lng/altitude/confidence).
- Centralize exceptions via `@RestControllerAdvice` returning RFC-9457 `ProblemDetail` (`400` validation, `404` missing mission, `409` invalid state/version conflict).
- Never accept raw flight commands from Frontend without Backend safety validation; on missing telemetry or low confidence transition UAV to `HOLD`.
- Expose `/health` (or Actuator `/actuator/health`) for MAS post-deploy verification.
- **Handoff & Diff Discipline**: Obey `TECHNICAL_SPEC` (`allowed_files`, `api_contract`); never alter API contracts without Architect/Human approval or elide diff hunks/symbols.
