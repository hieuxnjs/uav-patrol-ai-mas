---
name: jpa-query-performance
description: N+1 elimination, DTO projections, EntityGraph, pagination safety, and SQL query-count proof (distilled from alefiengo/spring-boot-tools and jaeyeopme/backend-patterns).
source_repos: [alefiengo/spring-boot-tools, jaeyeopme/backend-patterns]
target_agents: [Architect, Developer, Repair]
load_when: n_plus_1 or query or slow or pagination or dashboard_list or jpa
version: "1.0"
---

# JPA Query Performance — Compact Skill

## 1. N+1 Resolution Decision Matrix
| Endpoint Need | Optimal Pattern | Anti-Pattern to Avoid |
|---|---|---|
| Dashboard list (`GET /api/v1/missions`, `events`, `alerts`) | **DTO Projection** (JPQL `SELECT new ...Dto(...)` or interface projection) | Loading full `@Entity` graphs then mapping in Java |
| Single entity + known `@ManyToOne`/`@OneToOne` or 1 collection | **`@EntityGraph`** or **`JOIN FETCH`** | Default `FetchType.LAZY` accessed inside service/mapper loop |
| Paginated parent list needing 1+ child collections | **`@BatchSize(size = 50)`** / `hibernate.default_batch_fetch_size` + `Pageable` | **`JOIN FETCH` on collection + `Pageable`** (causes in-memory `HHH90003004` pagination & Cartesian blowup) |
| Multiple collections (`detections` + `alerts`) | Separate focused queries or DTO summary counts | Multiple `JOIN FETCH` on `List` bags (`MultipleBagFetchException`) |

## 2. Database, Pool & Pagination Rules
- Always enforce bounded `Pageable` (`size <= 100`) and deterministic `ORDER BY` (e.g., `captured_at DESC, id DESC`).
- Use `spring.jpa.open-in-view=false` so lazy-loading bugs fail fast in tests instead of leaking DB connections during JSON serialization.
- Add composite MySQL indexes matching filter+sort predicates (`(mission_id, captured_at DESC)`, `(severity, resolved)`).
- Keep HikariCP pool bounded (`maximum-pool-size` aligned with DB limits) and use `@Transactional(readOnly = true)` on read endpoints.

## 3. Mandatory Verification Proof
When fixing N+1, test/verify:
1. Before SQL count (`N+1`) vs After SQL count (`1` or `1 + ceil(N/batch)`).
2. Pagination totals (`totalElements`, page size) remain exact.
3. Zero `HHH90003004` firstResult/maxResults in-memory warning.
