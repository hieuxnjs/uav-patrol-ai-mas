# Contracts Giao tiếp Hệ thống — Project 2 (UAV Patrol)

> Hợp đồng dữ liệu dùng chung cho `Spring Boot Backend`, `React Dashboard`, `Vision Worker`, và **2 AI Model do thành viên khác phụ trách** (tổng hợp từ PDF 1 & PDF 2).

## 1. Luồng API Chính (Spring Boot Backend)

| Endpoint / Channel | Chiều | Mục đích |
|---|---|---|
| `POST /api/v1/missions` | Dashboard → Backend | Tạo Mission + danh sách Waypoints (WGS84, altitude m, speed m/s, rõ `altitudeRef`: `RELATIVE_HOME` \| `AMSL`) |
| `POST /api/v1/missions/{id}/validate` | Dashboard → Backend | Kiểm tra hợp lệ đường bay & Geofence |
| `POST /api/v1/missions/{id}/upload` | Dashboard → Backend | Upload Mission xuống MAVSDK Adapter (giai đoạn PX4) |
| `POST /api/v1/missions/{id}/start\|pause\|stop\|rth` | Dashboard → Backend | Điều khiển nhiệm vụ (Backend kiểm tra an toàn trước khi thực thi) |
| `GET /api/v1/missions/{id}/events` | Dashboard → Backend | Lịch sử sự kiện nhận diện & cảnh báo (có pagination) |
| `POST /api/v1/internal/media/presign-upload` | Vision Worker → Backend | Xin presigned URL upload ảnh/video trực tiếp lên MinIO/S3 (không gửi Base64 qua JSON) |
| `POST /api/v1/internal/detections` | Vision Worker / AI Model 2 → Backend | Đẩy metadata kết quả nhận diện theo frame (kèm `objectKey` & `eventId`) |
| `GET /api/v1/missions/{id}/stream` | Dashboard → Backend | Lấy HLS playlist URL (`.m3u8`) & `processingStatus` |
| `POST /api/v1/internal/telemetry` | Simulator / MAVSDK Adapter → Backend | Đẩy trạng thái UAV (GPS, pin, độ cao, tốc độ, flightMode) |
| `WS /ws/missions/{id}` | Backend → Dashboard (& Android) | Phát realtime telemetry, trạng thái UAV và cảnh báo |
| `GET /health` | MAS / Docker → Backend | Health check sau deploy bản mới |

## 2. Hợp đồng với 2 AI Model của Thành viên Khác

### AI Model 1 — Điều khiển bay & Video Realtime
- **Vai trò**: Hỗ trợ chức năng điều khiển bay (qua PX4/Adapter, **không** điều khiển trực tiếp động cơ bỏ qua cơ chế an toàn PX4) và xuất luồng video realtime.
- **Thông tin cần chốt với thành viên AI Model 1**:
  - Giao thức xuất video: `HLS` (khuyến nghị MVP cho video mô phỏng) \| `RTSP` \| `WebRTC` \| `UDP/RTP` (kèm URL/IP, port, codec, FPS, độ trễ, timestamp sync).
  - Payload lệnh bay / trạng thái nếu có tương tác với Backend hoặc PX4.

### AI Model 2 — Nhận diện người & Media Detection Contract
- **Quy tắc truyền ảnh/video**: Không nhúng Base64 trong JSON. Vision Worker upload binary trực tiếp lên MinIO/S3 qua presigned URL, sau đó gửi metadata về `POST /api/v1/internal/detections`.
- **Payload chuẩn gửi về Backend**:
```json
{
  "missionId": "MISSION_001",
  "uavId": "UAV_001",
  "cameraId": "CAM_FRONT_01",
  "detectionId": "DET_001",
  "eventId": "EVT_MISSION_001_1250_01",
  "objectKey": "missions/MISSION_001/detections/DET_001.jpg",
  "mediaType": "IMAGE",
  "contentType": "image/jpeg",
  "capturedAt": "2026-12-03T00:00:00+07:00",
  "frameId": 1250,
  "processingStatus": "STORED",
  "detections": [
    {
      "label": "person",
      "posture": "standing",
      "confidence": 0.95,
      "boundingBox": {"x": 100, "y": 150, "width": 80, "height": 180}
    }
  ],
  "inRestrictedZone": true,
  "estimatedLocation": {
    "latitude": 20.9871,
    "longitude": 105.8123,
    "source": "uav_position_estimate"
  }
}
```
- **Quy tắc Geo-tagging & An toàn**:
  - `bbox` chỉ là tọa độ pixel trên ảnh. Nếu thiếu thông số hiệu chuẩn camera + góc gimbal + địa hình, chỉ đánh dấu vị trí UAV tại thời điểm phát hiện (`"source": "uav_position_estimate"`).
  - Nếu `confidence` thấp hoặc dữ liệu telemetry thiếu → Backend/Worker chuyển trạng thái UAV sang `HOLD`.
