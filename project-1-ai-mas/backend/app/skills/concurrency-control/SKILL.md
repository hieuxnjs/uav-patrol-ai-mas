---
name: concurrency-control
description: Race condition diagnosis, optimistic/pessimistic locking, idempotency, and lease-based distributed locks for UAV Patrol (distilled from jaeyeopme/backend-patterns, redisson, KostasVam/distributed-lock).
source_repos: [jaeyeopme/backend-patterns, redisson/redisson, KostasVam/distributed-lock]
target_agents: [Architect, Developer, Repair]
load_when: race_condition or locking or concurrent or mission_update or detection_dedup
version: "1.0"
---

# Concurrency Control — Compact Skill

## 1. Mandatory Diagnosis Before Coding
Never slap `synchronized`, `@Transactional`, `@Version`, or Redis Lock blindly. First identify the exact race scenario and pick the minimal safe mechanism:

| UAV Patrol Race Scenario | Root Cause | Required Mechanism |
|---|---|---|
| Two requests update same `Mission` | Lost update | **Optimistic Lock**: `@Version private Long version;` + retry/409 `ObjectOptimisticLockingFailureException` |
| Duplicate `detection` / `alert` from Vision retry | Non-idempotent retry | **Idempotency Key + DB Unique Constraint**: `UNIQUE(event_id)` or `UNIQUE(mission_id, frame_id, camera_id)` |
| Concurrent alert escalation / quota check | Read-check-write race | **Short Pessimistic Lock** (`@Lock(LockModeType.PESSIMISTIC_WRITE)` or atomic `UPDATE ... WHERE status = ...`) |
| Two Workers claim same video/transcode job | Competing consumers | **Atomic DB Job Claim + Lease** (`UPDATE jobs SET owner=?, lease_until=? WHERE id=? AND (owner IS NULL OR lease_until < NOW())`) |
| Multi-instance coordination across JVM nodes | Cross-process mutual exclusion | **Redis Lease Lock** (Redisson `RLock` with watchdog/TTL + ownership token + backoff/jitter) — ONLY when DB uniqueness/optimistic lock is insufficient |

## 2. Safety & Deadlock Prevention Rules
- Keep `@Transactional` blocks short: **NEVER** hold DB locks (`FOR UPDATE`) while calling external AI/MinIO/HTTP APIs or running N+1 loops.
- Acquire multi-row locks in deterministic ID order to prevent deadlocks.
- Distributed locks MUST carry TTL + ownership token + stale lease recovery; never rely on lock alone without DB state validation.
- Verify fix with a concurrent test (`ExecutorService` + `CountDownLatch`) proving zero lost updates / zero duplicate alerts.
