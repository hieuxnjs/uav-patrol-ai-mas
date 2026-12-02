---
name: media-pipeline-testing
description: Testing MinIO/S3 presigned upload, MySQL metadata consistency, HLS playlist/segments, and error edge cases (distilled from Rendition, Cloud-Native-Media-Pipeline, AI-Agent-QA-Skills-Lab-Repo).
source_repos: [aayushkdev/rendition, saiprasadgudari/Cloud-Native-Media-Pipeline, SaiHemanthMaddi/AI-Agent-QA-Skills-Lab-Repo]
phase: 2
version: "1.0"
---

# Media Pipeline Testing — Tester Compact Skill

## 1. End-to-End Media Integrity Checks (UAV Patrol)
| Stage | What Tester Verifies | Fail Condition |
|---|---|---|
| Presigned Upload | `POST /internal/media/presign-upload` returns signed URL + deterministic `objectKey` | API proxies raw bytes or accepts Base64 image in JSON |
| Object Storage & DB | Binary uploaded to MinIO/S3; `detection` row in MySQL matches `objectKey`, `mediaType`, `checksum` | Orphaned DB row pointing to missing `objectKey`, or raw overwritten by annotated |
| Retrieval / HLS | Dashboard signed `GET` URL / `.m3u8` playlist + `.ts/.m4s` segments return `200` with valid `Content-Type` | Expired/broken URL, `403/404`, or empty playlist when `processingStatus == READY` |
| Worker Retry & Recovery | Simulate FFmpeg fail / worker crash mid-transcode | Job stuck in `TRANSCODING` forever instead of retrying or transitioning to `FAILED` |

## 2. Negative & Security Edge Cases
- Reject invalid `contentType` (e.g., `application/x-sh`), oversized media, and path-traversal `objectKey` (`../`).
- Missing source object in MinIO when confirming metadata -> return `400/404`, never mark `READY`.
- Confirm zero large binary buffers or Base64 strings appear in Spring Boot logs or REST JSON payloads.
