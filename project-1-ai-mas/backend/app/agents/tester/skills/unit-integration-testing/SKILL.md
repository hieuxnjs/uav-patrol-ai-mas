---
name: unit-integration-testing
description: Spring Boot JUnit 5, Mockito, MockMvc, DataJpaTest, and Testcontainers patterns (distilled from alefiengo/spring-boot-tools spring-boot-testing and testcontainers-java).
source_repos: [alefiengo/spring-boot-tools, testcontainers/testcontainers-java]
phase: 1
version: "1.0"
---

# Unit & Integration Testing — Tester Compact Skill

## 1. Spring Boot Test Selection (Match Project Version First)
Inspect `pom.xml` before choosing annotations (Boot 3 / JUnit 5 default for Project 2; never assume Boot 4 / JUnit 6 unless `pom.xml` declares it):

| Scope | Preferred Annotation / Tool | When to Use |
|---|---|---|
| Pure domain / geofence / state machine | Plain JUnit 5 + AssertJ + Mockito | Fast (`<50ms`), zero Spring context needed |
| Controller validation & `ProblemDetail` | `@WebMvcTest(XController.class)` + `MockMvc` | Verify HTTP status (`400`/`404`/`409`), JSON fields, auth rules |
| JPA queries, constraints, `@Version` | `@DataJpaTest` (H2 MySQL-mode or Testcontainers MySQL) | Verify SQL behavior, unique keys, optimistic locking |
| Full stack with real DB/Broker/MinIO | `@SpringBootTest` + `@Testcontainers` (`@ServiceConnection`) | Only when Docker socket is enabled outside `--network=none` sandbox |

## 2. Isolation & Sandbox Rules
- Remember `ai-mas` runs `mvn test` in `--network=none` Docker sandbox: default unit/slice tests MUST pass offline without external internet or live cloud endpoints.
- Use deterministic test fixtures (`UAV_001`, fixed `Instant`, explicit WGS84 coords); never rely on `Thread.sleep()` — use `Awaitility` for async checks.
- Report exact Surefire XML path (`target/surefire-reports/TEST-*.xml`) and failing method + assertion diff.
