---
name: concurrency-testing
description: Reproducing and verifying race conditions, duplicate detections, optimistic/pessimistic locks, and job-claim mutual exclusion (distilled from jaeyeopme/backend-patterns, testcontainers-java).
source_repos: [jaeyeopme/backend-patterns, testcontainers/testcontainers-java, petrkindlmann/qa-skills]
phase: 2
version: "1.0"
---

# Concurrency Testing — Tester Compact Skill

## 1. Mandatory UAV Concurrency Test Scenarios
| Scenario | Test Setup (`N >= 10` threads) | Pass Criterion |
|---|---|---|
| Two Workers claim same `video_job` | `ExecutorService` + `CountDownLatch` racing `claimJob(jobId, workerId)` | **Exactly 1** worker succeeds; `N-1` rejected/skipped; DB `owner` matches winner |
| Concurrent updates to same `Mission` | Parallel `PATCH/POST` transitions on same `missionId` | Zero lost updates; stale version gets `409` (`OptimisticLockingFailureException`) |
| Duplicate `detection` / `alert` retries | Send identical `eventId` `N` times concurrently | **Exactly 1** detection/alert persisted; duplicates handled idempotently |
| Lease expiry & stale job recovery | Simulate crashed worker (`lease_until < now`) then second worker claims | Second worker recovers job cleanly without double-execution while lease is active |

## 2. Reproduction & Evidence Rules
- Always synchronize worker threads with a start barrier (`CountDownLatch ready + start`) so contention actually collides.
- Assert **final database state** (row count, version number, balance/quota invariants) after `Future.get()` completes for all threads.
- When reporting a `RACE_CONDITION` bug, include: thread count, reproduction steps, expected vs actual DB state, and `suggestedArea` (e.g., `@Version`, `UNIQUE(event_id)`, or atomic `UPDATE ... WHERE`).
