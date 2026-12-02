# Hệ thống UAV Tuần tra thông minh + AI MAS

Workspace gốc được tách thành **2 dự án độc lập** bám sát tài liệu thiết kế tổng quan (`UAV Tuần tra thông minh + AI MAS`) và tài liệu chi tiết (`UAV Project – Thiết kế bản đồ 2D và tích hợp mô phỏng 3D`):

```
.
├── project-1-ai-mas/         # PROJECT 1: AI Multi-Agent System (chốt hoàn thiện trước)
│   ├── backend/              # FastAPI, LangGraph (BA/Architect/Developer/QA), Skills, LLM Gateway, Git & Sandbox
│   ├── frontend/             # React + TypeScript Dashboard điều khiển MAS & phê duyệt
│   ├── sandbox/              # Dockerfiles chạy build/test cô lập cho code AI sinh ra
│   ├── docs/                 # Tài liệu kiến trúc, ADR, prompt specs, UI skills & design system
│   └── docker-compose.yml
│
├── project-2-uav-patrol/     # PROJECT 2: UAV Tuần tra thông minh (Project 1 sinh code vào đây)
│   ├── backend/              # Java Spring Boot (Mission, Waypoints, State Machine, Geofence, WebSocket, MySQL)
│   ├── dashboard/            # React + TypeScript (+ Leaflet/OSM, Video Stream, Telemetry, Panel MAS)
│   ├── vision-worker/        # Python Video/Simulator + Adapter kết nối 2 AI Model của thành viên nhóm
│   ├── contracts/            # API/WebSocket & AI Model 1/2 JSON contracts
│   ├── mavsdk-adapter/       # Python MAVSDK Adapter cho PX4 SITL + Gazebo (giai đoạn mở rộng)
│   ├── android/              # Kotlin Android App (giai đoạn sau, dùng chung Spring Boot Backend)
│   └── docker-compose.yml
│
└── docs/                     # Tài liệu đánh giá liên dự án & audit Project 1
```

## Lộ trình thực hiện
1. **Giai đoạn hiện tại — Chốt Project 1 (`project-1-ai-mas/`)**: Hoàn tất các điểm còn thiếu trong [project-1-readiness-audit.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/docs/project-1-readiness-audit.md) để MAS sinh được cả Backend (Spring Boot) và Frontend (React), chạy test thật trong Docker Sandbox, deploy + health check + rollback an toàn.
2. **Giai đoạn tiếp theo — Sinh & tích hợp Project 2 (`project-2-uav-patrol/`)**: Dùng Project 1 sinh code cho từng module của Project 2 và kết nối với 2 AI Model do thành viên khác phụ trách theo [ai-models-and-api-contracts.md](file:///home/hieu/.gemini/antigravity/scratch/ai-mas/project-2-uav-patrol/contracts/ai-models-and-api-contracts.md).
