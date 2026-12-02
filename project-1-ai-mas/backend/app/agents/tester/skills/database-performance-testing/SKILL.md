---
name: database-performance-testing
description: Detecting N+1 queries via SQL statement counts, scaling 10 vs 100 rows, and verifying pagination & Hibernate warnings (distilled from alefiengo/spring-boot-tools and jaeyeopme/backend-patterns).
source_repos: [alefiengo/spring-boot-tools, jaeyeopme/backend-patterns]
phase: 2
version: "1.0"
---

# Database Performance Testing — Tester Compact Skill

## 1. N+1 & Query Count Verification Protocol
Enable `spring.jpa.properties.hibernate.generate_statistics=true` and `SessionFactory.getStatistics()`:
1. Seed `N = 10` missions (each with detections + alerts) -> call `GET /api/v1/missions?page=0&size=10` -> record `Q10 = stats.getPrepareStatementCount()`.
2. Seed `N = 100` missions -> call `GET /api/v1/missions?page=0&size=50` -> record `Q100`.
3. **Fail Condition**: If `Q100` scales linearly with `N` (e.g., `Q100 > 5` on a single page list), flag **`N_PLUS_ONE_QUERY`** bug!

## 2. Pagination & Fetch Safety Checks
- Verify `totalElements`, `totalPages`, and `content.size()` match expected page bounds (catches `JOIN FETCH` + `Pageable` duplicate/truncation bugs).
- Watch logs for Hibernate warning `HHH90003004: firstResult/maxResults specified with collection fetch; applying in memory` -> treat as `HIGH` performance defect.
- Verify `spring.jpa.open-in-view=false`: JSON serialization of controller DTOs must never trigger lazy SQL queries outside service transactions.

## 3. Bug Evidence Format
Report exact: endpoint, `Q10` vs `Q100` SQL count, offending entity/association, and recommended fix (`DTO projection`, `@EntityGraph`, or `@BatchSize`).
