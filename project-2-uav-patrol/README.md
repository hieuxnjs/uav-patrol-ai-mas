# Project 2 — UAV Tuần tra thông minh (UAV Patrol)

> **Trạng thái hiện tại**: Khung cấu trúc chuẩn (`scaffold`) bám sát 2 tài liệu thiết kế hệ thống. Mã nguồn tính năng sẽ do **Project 1 (`../project-1-ai-mas/`)** sinh và kiểm thử sau khi chốt xong Project 1.

## Cấu trúc thư mục bám sát tài liệu thiết kế

| Thư mục | Vai trò | Công nghệ theo PDF | Phụ trách / Phạm vi |
|---|---|---|---|
| `backend/` | API Mission, Waypoints, State Machine UAV (`IDLE -> PATROLLING -> WARNING -> HOLD -> COMPLETED/STOPPED`), Geofence Rules, WebSocket | Java 21 + Spring Boot + MySQL | MVP (PDF 1 & PDF 2) — Mục tiêu chính để Project 1 sinh patch & chạy `mvn test` |
| `dashboard/` | Giao diện điều hành: Bản đồ 2D (Leaflet + OpenStreetMap), Video stream, Telemetry, Cảnh báo, Panel tích hợp MAS | React + TypeScript (+ Electron tùy chọn) | MVP (PDF 1 & PDF 2) |
| `vision-worker/` | Đọc video mẫu / mô phỏng tuần tra + Adapter kết nối **2 AI Model** của thành viên nhóm | Python, OpenCV, YOLO | MVP (PDF 1) |
| `contracts/` | Hợp đồng JSON/API/WebSocket giữa Backend, Dashboard, Vision/AI Model 1 & 2 và MAVSDK | JSON Schema / Markdown | Thống nhất trước khi tích hợp |
| `mavsdk-adapter/` | Kết nối PX4 SITL + Gazebo qua MAVLink, upload Mission & đồng bộ Global Position (WGS84) | Python MAVSDK | Giai đoạn mở rộng 3D (PDF 2) |
| `android/` | Ứng dụng di động theo dõi UAV, telemetry, video, cảnh báo (dùng chung Spring Boot Backend) | Kotlin | Giai đoạn sau (PDF 2) |

## Nguyên tắc kiến trúc (từ PDF)
1. **MAS không nằm trong vòng điều khiển UAV realtime**: Project 1 chỉ thao tác ở tầng mã nguồn (`git patch -> Docker test -> human approve -> deploy`).
2. **Vision AI và MAS không gọi trực tiếp nhau**: Mọi sự kiện/detection đi qua Spring Boot Backend (`/api/v1/internal/detections`, `/ws/missions/{id}`).
3. **An toàn bay**: Frontend không gửi lệnh trực tiếp xuống PX4/UAV; mọi lệnh (`Start`, `Pause`, `Return-to-Home`) qua Backend kiểm tra điều kiện. Nếu độ tin cậy nhận diện thấp hoặc thiếu dữ liệu → chuyển sang `HOLD`.
