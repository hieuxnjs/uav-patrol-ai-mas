---
name: video-processing-streaming
description: Decoupled FFmpeg transcoding, HLS playlist/segment pipeline, stale job recovery, and streaming trade-offs (distilled from ByteCast and Rendition).
source_repos: [haithembenkhalef/bytecast-streaming, aayushkdev/rendition]
target_agents: [Architect, Developer]
load_when: video or hls or ffmpeg or stream or transcode or playback
version: "1.0"
---

# Video Processing & Streaming — Compact Skill

## 1. Decoupled Pipeline (API vs Worker)
Never run `ffmpeg` synchronously inside a Spring Boot HTTP request thread.
```
MinIO raw video -> Outbox/Queue job -> Video Worker (FFmpeg) -> HLS (.m3u8 + .ts/.m4s) in MinIO -> Signed URL -> React Player
```

## 2. Protocol Choice for UAV Patrol
- **HLS (Default for MVP video simulation & patrol replay)**: Adaptive segments (e.g., `720p`/`480p`), HTTP-cacheable, works cleanly behind Spring Boot signed URLs + `hls.js`.
- **WebRTC / RTSP**: Use ONLY when strict sub-second live drone control feedback is explicitly required.

## 3. Worker Job State Machine & Reliability
Track every transcoding job in MySQL (`video_jobs`):
`PENDING -> CLAIMED -> PROBED -> TRANSCODING -> READY | FAILED`
- **Source Probe First**: Run `ffprobe` to verify codec/resolution/duration before choosing target profiles (do not upscale `480p` to `1080p`).
- **Atomic Job Claim + Lease**: Worker claims job with `lease_expires_at`; background sweeper resets expired `CLAIMED/TRANSCODING` jobs (`stale job recovery`) up to `max_retries`.
- **Idempotent Output Prefix**: Write segments to `missions/{missionId}/hls/{videoId}/` and mark `READY` only after `master.m3u8` upload succeeds.
- **Dashboard Delivery**: Expose `GET /api/v1/missions/{id}/stream` returning playlist URL + `processingStatus` (`READY`, `PROCESSING`, `FAILED`).
