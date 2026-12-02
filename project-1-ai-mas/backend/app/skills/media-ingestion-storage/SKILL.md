---
name: media-ingestion-storage
description: Direct-to-MinIO/S3 image & video ingestion, presigned URLs, metadata separation, and chunked upload rules (distilled from Rendition, Cloud-Native-Media-Pipeline, video-ingestion-platform).
source_repos: [aayushkdev/rendition, saiprasadgudari/Cloud-Native-Media-Pipeline, jameshenry2020/video-ingestion-platform]
target_agents: [Architect, Developer]
load_when: media or image or video or upload or minio or s3 or snapshot or storage
version: "1.0"
---

# Media Ingestion & Storage — Compact Skill

## 1. Golden Architecture Rule
**Spring Boot NEVER proxies or buffers raw images/videos in JVM memory or Base64 JSON.**
- **MinIO / S3**: Stores binary media (`raw` frame/video, `annotated` image, `thumbnail`, HLS segments).
- **Spring Boot**: Issues presigned URLs, enforces auth/ACL, persists metadata in MySQL, and tracks `processingStatus`.
- **Vision Worker / Client**: Uploads binary directly to MinIO/S3, then submits lightweight metadata JSON to Spring Boot.

## 2. Standard Flows
### A. Image / Detection Snapshot Flow
1. Worker calls `POST /api/v1/internal/media/presign-upload` (`missionId`, `detectionId`, `mediaType=IMAGE`, `contentType=image/jpeg`) -> gets short-lived `uploadUrl` + deterministic `objectKey` (`missions/{missionId}/detections/{detectionId}.jpg`).
2. Worker `PUT`s binary directly to MinIO/S3.
3. Worker calls `POST /api/v1/internal/detections` with metadata (`missionId`, `cameraId`, `detectionId`, `eventId`, `objectKey`, `mediaType`, `capturedAt`, `confidence`, `bbox`, `checksum`).
4. Keep `raw` and `annotated` object keys separate; generate lightweight thumbnail for fast Dashboard grid rendering.
5. Dashboard reads via short-lived presigned `GET` URL (never expose internal bucket credentials).

### B. Large Video Flow (Chunked / Resumable)
- Support multipart / chunked S3 upload (`initiate -> presign part -> complete`) so interrupted patrol video uploads resume without re-sending from 0%.
- Validate `contentType`, `maxSizeBytes`, and path-safe `objectKey` before issuing presigned URLs.
