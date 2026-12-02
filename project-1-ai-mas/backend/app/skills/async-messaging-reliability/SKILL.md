---
name: async-messaging-reliability
description: Transactional Outbox, idempotent event consumers, bounded retry/DLQ, and Resilience4j fault isolation (distilled from spring-distributed-system-patterns and Rendition).
source_repos: [iam-ssrivastav/spring-distributed-system-patterns, aayushkdev/rendition]
target_agents: [Architect, Developer, Repair]
load_when: outbox or kafka or rabbitmq or redis_queue or async or retry or circuit_breaker or dual_write
version: "1.0"
---

# Async Messaging & Reliability — Compact Skill

## 1. Eliminate Dual-Write Failures (Transactional Outbox)
Never commit to MySQL and then call `kafkaTemplate.send()` / `rabbitTemplate.convertAndSend()` outside atomic guarantee.
- **Pattern**: In ONE `@Transactional` block, save domain state (`Detection` / `Alert` / `VideoJob`) AND insert row into `outbox_events(id, aggregate_type, aggregate_id, event_type, payload_json, status, retry_count, next_retry_at)`.
- **Relay / Poller**: Scheduled relay reads `PENDING` rows (`FOR UPDATE SKIP LOCKED`), publishes to broker/WebSocket, marks `SENT` (or increments `retry_count` with exponential backoff + jitter -> `DEAD` after max attempts).

## 2. Idempotent Consumer & Deduplication
- Every detection/alert message carries unique `eventId`.
- Consumer records processed `eventId` in `processed_events(event_id PRIMARY KEY)` inside the same DB transaction; duplicate deliveries return `200/ACK` cleanly without duplicating alerts.

## 3. External AI Model & Broker Resilience (Resilience4j)
- Wrap calls to **AI Model 1 / AI Model 2** or MAVSDK Adapter with explicit **Timeout** + **Circuit Breaker** + bounded **Retry** (only on transient 5xx/timeout, never on 400).
- Fallback rule for UAV Patrol: when AI/telemetry stream degrades or times out, emit `DEGRADED` status and hold unsafe autonomous transitions (`HOLD`).
