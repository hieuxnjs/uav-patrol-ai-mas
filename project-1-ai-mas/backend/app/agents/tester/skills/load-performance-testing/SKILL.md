---
name: load-performance-testing
description: k6 load, concurrency, and WebSocket threshold testing for UAV Patrol APIs (distilled from grafana/k6, petrkindlmann/qa-skills, AI-Agent-QA-Skills-Lab-Repo).
source_repos: [grafana/k6, petrkindlmann/qa-skills, SaiHemanthMaddi/AI-Agent-QA-Skills-Lab-Repo]
phase: 3
version: "1.0"
---

# Load & Performance Testing (k6) — Tester Compact Skill

## 1. UAV Patrol k6 Target Scenarios
1. **Dashboard Polling & Lists**: Concurrent operators hitting `GET /api/v1/missions` + `/events` + `/alerts`.
2. **Detection Ingestion Burst**: Multiple Vision Workers posting metadata to `POST /api/v1/internal/detections` simultaneously.
3. **Media URL Fetch**: Concurrent signed URL / HLS playlist requests.
4. **WebSocket Fan-out**: Concurrent clients connected to `/ws/missions/{id}` receiving telemetry bursts.

## 2. Mandatory k6 Thresholds (Pass / Fail Gate)
Every k6 script MUST define hard `thresholds`:
```javascript
export const options = {
  vus: 20,
  duration: '30s',
  thresholds: {
    http_req_failed: ['rate<0.01'],      // <1% errors
    http_req_duration: ['p(95)<300'],    // p95 < 300ms for metadata APIs
  },
};
```
- Capture and report: `vus`, `reqs/s`, `p50`, `p95`, `p99`, and `http_req_failed` rate from k6 summary JSON.
- Run k6 against isolated staging/compose target (never against `--network=none` unit sandbox).
- On threshold breach, correlate with DB connection pool exhaustion, GC pauses, or N+1 SQL queries before routing to Developer.
