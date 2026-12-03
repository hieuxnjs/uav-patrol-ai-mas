# Đặc tả Màn hình & Thư viện UI — Project 2 (UAV Patrol)

> Tài liệu này ánh xạ **Nhóm B – UI Component Libraries** (`shadcn/ui`, `Apache ECharts`, `Leaflet + OpenStreetMap` theo PDF 2, `MapLibre GL JS` tùy chọn mở rộng 3D, `Playwright`) vào 6 màn hình cốt lõi của **UAV Command & Monitoring Center**, làm chuẩn đầu vào cho `BA`, `Architect`, `Developer` và `QA` Agent trong `ai-mas`.

---

## 1. Phân vai Thư viện Nhóm B

| Thư viện | Repo tham chiếu | Vai trò trong Project 2 (UAV Patrol) | Quy tắc sử dụng cho Developer Agent |
|---|---|---|---|
| **shadcn/ui** | `shadcn-ui/ui` | Nền tảng UI primitives (`Button`, `Badge`, `Card`, `Dialog`, `AlertDialog`, `Table`, `Tabs`, `Select`, `Sheet`, `Tooltip`, `Skeleton`) | Kết hợp `CVA` (`class-variance-authority`) + `cn()`. Luôn đặt component tái sử dụng tại `src/components/ui/` hoặc `src/components/<domain>/`. |
| **Apache ECharts** | `apache/echarts` | Biểu đồ thống kê phát hiện, tần suất cảnh báo theo thời gian, trạng thái nhiệm vụ tuần tra | Dùng dark palette (`#2563EB`, `#06B6D4`, `#F59E0B`, `#EF4444`), bọc `ResizeObserver`, bắt buộc `chart.dispose()` khi unmount. |
| **Leaflet + OpenStreetMap** (`MapLibre GL JS` tùy chọn) | `Leaflet/Leaflet` | Bản đồ khu vực tuần tra 2D (PDF 2), marker UAV realtime, waypoint kéo thả, vùng giới hạn (geofence) | Container phải có `min-h-[360px] h-full w-full`; bắt buộc `map.remove()` khi unmount; marker UAV hiển thị hướng bay + trạng thái dual-encoded. |
| **Playwright** | Visual & E2E QA | Chụp screenshot (`1440x900`, `1024x768`), kiểm tra DOM, console errors, WebSocket offline state | Chạy trong bước QA sau khi `tsc` và `vite build` pass. |

---

## 2. Đặc tả 6 Màn hình UAV Patrol

### 2.1 `Overview` — Tổng quan đội bay
- **Bố cục**: `sidebar-dashboard` (KPI strip gọn trên cùng <= 88px + lưới 12 cột bên dưới).
- **Thành phần**:
  - `FleetKpiBar`: Tổng UAV, UAV đang bay (`ACTIVE`), nhiệm vụ đang chạy, cảnh báo chưa xử lý (`CRITICAL`/`WARN`).
  - `PatrolMapPreview` (`MapLibre GL JS`): Vị trí toàn bộ đội UAV + vùng tuần tra tổng thể.
  - `AlertSummaryChart` (`Apache ECharts`): Biểu đồ cột/donut trạng thái nhiệm vụ & cảnh báo 24h.
  - `ActiveMissionTable` (`shadcn/ui Table`): Danh sách nhiệm vụ đang chạy, tiến độ %, nút nhảy nhanh sang `LiveMonitoring`.

### 2.2 `LiveMonitoring` — Giám sát trực tiếp (Màn hình Pilot ưu tiên số 1)
- **Bố cục**: `ops-split-canvas` (Desktop 12 cột):
  - **Cột trái/trung tâm (`col-span-8`, chiếm >= 65% chiều ngang)**:
    - `LiveVideoPanel`: Khung video stream / mô phỏng RTSP-WebRTC/HLS kèm overlay tối (`UAV ID`, FPS, độ tin cậy model nhận diện, timestamp `tabular-nums`, trạng thái `LIVE` / `SIGNAL_LOST`).
    - `PatrolMap` (`MapLibre GL JS`): Bản đồ tương tác hiển thị marker UAV realtime, quỹ đạo đã bay, vùng tuần tra (polygon xanh dương/cyan) và vùng cấm bay/cảnh giới (polygon đỏ đứt nét).
  - **Cột phải (`col-span-4`, chia vùng cuộn độc lập)**:
    - `UavStatusCard`: Pin (%), độ cao (m), tốc độ (m/s), tọa độ GPS, cường độ sóng, trạng thái (`ACTIVE`/`WARN`/`CRITICAL`/`OFFLINE`). Kèm nút tác vụ quan trọng (**Return to Home / Abort Mission**) có `AlertDialog` xác nhận.
    - `AlertPanel`: Danh sách cảnh báo ưu tiên cao (ghim `CRITICAL` lên đầu) + nút `Acknowledge` / `Resolve` có xác nhận và toast phản hồi.
    - `DetectionEventList`: Dòng sự kiện nhận diện realtime (loại đối tượng, confidence %, thời gian, vị trí) click để highlight trên `PatrolMap`.
- **Trạng thái bắt buộc**: `loading` (Skeleton khớp tỷ lệ Video/Map), `empty` (chưa chọn UAV / chưa có phát hiện), `error` (lỗi API kèm nút Retry), `ws_disconnected` (banner/badge `"Telemetry Offline — Reconnecting"` + thời điểm dữ liệu cuối).

### 2.3 `MissionManagement` — Quản lý nhiệm vụ tuần tra
- **Bố cục**: `sidebar-table-drawer`.
- **Thành phần**: `MissionFilterBar` (trạng thái, UAV, khoảng thời gian), `MissionTable` (`shadcn/ui Table`), `MissionDetailDrawer` (`shadcn/ui Sheet`) hiển thị lịch sử + `WaypointsPreview` (`MapLibre`).
- **Tác vụ cần xác nhận**: Tạo/Hủy/Tạm dừng nhiệm vụ tuần tra (`AlertDialog` + thông báo kết quả).

### 2.4 `DetectionEvents` — Lịch sử đối tượng nhận diện
- **Bố cục**: `split-feed-inspector`.
- **Thành phần**: `DetectionFilterBar` (loại đối tượng, ngưỡng confidence, UAV), `DetectionEventTable`, `FrameSnapshotModal` (`shadcn/ui Dialog`) hiển thị ảnh chụp khung hình + bounding box + tọa độ trên bản đồ mini.

### 2.5 `AlertCenter` — Trung tâm xử lý cảnh báo
- **Bố cục**: `priority-triage-split`.
- **Thành phần**: `AlertSeverityTabs` (`ALL`, `CRITICAL`, `WARNING`, `RESOLVED`), `AlertQueueList`, panel chi tiết kèm `AlertActionConfirmDialog` (xác nhận trước khi đóng/leo thang cảnh báo) và audit trail người xử lý.

### 2.6 `Analytics` — Phân tích hiệu suất & thống kê
- **Bố cục**: `kpi-chart-grid`.
- **Thành phần** (dùng `Apache ECharts`):
  - `DateRangeToolbar` (7d / 30d / custom + filter UAV).
  - `DetectionTrendChart`: Biểu đồ đường/area số lần phát hiện theo thời gian.
  - `AlertFrequencyChart`: Biểu đồ cột xếp chồng tần suất cảnh báo theo mức độ.
  - `UavEfficiencyChart`: Thời gian bay, tỷ lệ hoàn thành nhiệm vụ, mức tiêu thụ pin trung bình.

---

## 3. Kế hoạch thử nghiệm Pilot (`LiveMonitoring`) & 4 Tiêu chí Nghiệm thu

Prompt mẫu gửi vào `ai-mas`:
> *"Hãy xây dựng trang Live Monitoring cho hệ thống UAV Patrol. Giao diện có sidebar, trạng thái UAV, khu vực hiển thị video, bản đồ tuần tra, danh sách sự kiện nhận diện và bảng cảnh báo. Sử dụng React, TypeScript, Tailwind CSS và shadcn/ui. Thiết kế theo phong cách trung tâm điều hành hiện đại, hỗ trợ Dark Mode."*

| Tiêu chí nghiệm thu | Cách kiểm chứng |
|---|---|
| 1. Đúng bố cục & yêu cầu | Sidebar + Header + Video/Map `>= 60%` viewport trên `1440x900`; đủ 5 component (`UavStatusCard`, `LiveVideoPanel`, `PatrolMap`, `DetectionEventList`, `AlertPanel`). |
| 2. Component tái sử dụng được | Mỗi component nằm tách biệt theo domain, nhận props typed qua TypeScript interface, dùng token CSS + `shadcn/ui` primitives. |
| 3. Hoạt động với API thật của Project 2 | Dữ liệu nạp qua service/WebSocket hook; xử lý đủ 4 trạng thái `loading`, `empty`, `error`, `ws_disconnected`. |
| 4. MAS tự kiểm tra & sửa lỗi UI | `QAAgent` chạy `frontend_typecheck` + `frontend_build` + `playwright_smoke`, phát hiện lỗi theo checklist `web-design-reviewer` (`UI-01..UI-07`) và `DeveloperAgent` (`run_repair`) tự vá trong `allowed_files`. |
