---
name: api-contract-testing
description: REST API verification with REST Assured and OpenAPI fuzz/schema testing with Schemathesis (distilled from rest-assured, schemathesis, petrkindlmann/qa-skills).
source_repos: [rest-assured/rest-assured, schemathesis/schemathesis, petrkindlmann/qa-skills]
phase: 1
version: "1.0"
---

# API Contract Testing — Tester Compact Skill

## 1. Contract Coverage Matrix (Project 2 UAV APIs)
Verify every endpoint against agreed contracts (`/api/v1/missions`, `/detections`, `/events`, `/media/presign-upload`, `/health`):
- **Schema & Status**: Correct HTTP status (`201` create, `200` ok, `400` invalid input, `404` missing ID, `409` invalid mission state or `@Version` conflict).
- **Boundary & Fuzz Inputs (Schemathesis mindset)**:
  - Null/empty `missionId`, negative `altitude`, `latitude` outside `[-90, 90]`, `longitude` outside `[-180, 180]`, `confidence` outside `[0.0, 1.0]`.
  - Oversized `page`/`size` (`size=10000` must cap or return `400`).
  - Reject Base64 binary payloads if endpoint expects `objectKey` metadata only.

## 2. REST Assured Test Pattern
- Assert status code, `Content-Type: application/json`, required response keys, and `ProblemDetail` (`title`, `status`, `detail`) on error responses.
- For state endpoints (`start -> pause -> stop -> rth`), assert both the HTTP response AND persisted state via follow-up `GET`.
- Check no internal stack traces, SQL errors, or credentials leak in `5xx`/`4xx` response bodies.
