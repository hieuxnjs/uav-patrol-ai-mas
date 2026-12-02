# UAV Command & Monitoring Center — Design System Tokens

> **Nguồn tổng hợp**: `nextlevelbuilder/ui-ux-pro-max-skill` (Design System Reasoning) + `wshobson/agents` (`tailwind-design-system`) + `anthropics/skills` (`frontend-design`).
> **Mục tiêu**: Chuẩn hóa token cho Project 2 – UAV Patrol để `ArchitectAgent` và `DeveloperAgent` không tự chọn màu/font tùy ý, đồng thời giữ ngữ cảnh prompt gọn nhẹ.

---

## 1. Bảng màu chuẩn (Dark-First Operations Palette)

| Token CSS | Hex | OKLCH (Tailwind v4) | Vai trò |
|---|---|---|---|
| `--bg-canvas` | `#0B1120` | `oklch(0.17 0.03 260)` | Nền chính ứng dụng (App Shell) |
| `--bg-surface` | `#111827` | `oklch(0.21 0.02 260)` | Card, Panel, Sidebar, Header |
| `--bg-elevated` | `#1E293B` | `oklch(0.28 0.03 257)` | Hover row, Dropdown, Modal, Drawer |
| `--border-subtle` | `#1E293B` | `oklch(0.28 0.03 257)` | Viền 1px phân tách panel |
| `--text-primary` | `#F8FAFC` | `oklch(0.98 0.005 247)` | Chữ chính (độ tương phản > 13:1 trên nền tối) |
| `--text-muted` | `#94A3B8` | `oklch(0.71 0.03 257)` | Nhãn phụ, metadata, timestamp |
| `--accent-primary` | `#2563EB` | `oklch(0.55 0.21 262)` | Nút hành động chính, active nav |
| `--accent-telemetry` | `#06B6D4` | `oklch(0.71 0.14 205)` | Đường bay UAV, telemetry highlight |
| `--status-ok` | `#10B981` | `oklch(0.70 0.16 162)` | `ACTIVE` / `NORMAL` / `CONNECTED` |
| `--status-warn` | `#F59E0B` | `oklch(0.77 0.17 70)` | `WARNING` / `LOW_BATTERY` / `DELAYED` |
| `--status-crit` | `#EF4444` | `oklch(0.63 0.22 25)` | `CRITICAL` / `INTRUSION` / `LOST_LINK` |
| `--status-off` | `#64748B` | `oklch(0.55 0.03 257)` | `OFFLINE` / `IDLE` / `DISCONNECTED` |

### Quy tắc sử dụng màu sắc (bắt buộc)
1. **Tối đa 2 màu nhấn** trên cùng một màn hình (`--accent-primary` + `--accent-telemetry`); các màu trạng thái chỉ dùng cho badge/cảnh báo/marker.
2. **Dual-encoding cho trạng thái**: Mọi trạng thái (`ACTIVE`, `WARN`, `CRITICAL`, `OFFLINE`) phải có **cả màu sắc và nhãn chữ** (tùy chọn kèm icon), không dùng chấm tròn màu đơn lẻ.
3. **Độ tương phản**: Text thường `>= 4.5:1`, text telemetry cỡ nhỏ/overlay trên video hoặc bản đồ phải có nền mờ (`bg-slate-950/80 backdrop-blur-sm`).

---

## 2. Typography & Spacing

| Vai trò | Font Family | Kích thước / Weight | Ghi chú kỹ thuật |
|---|---|---|---|
| UI / Navigation | `Inter`, system-ui | `14px` (`text-sm`) / `400–600` | Không dùng chữ in hoa toàn bộ tràn lan |
| Tiêu đề Panel | `Inter` | `15px–16px` / `600` | Compact header `<= 44px` |
| Telemetry / Tọa độ / ID | `JetBrains Mono`, monospace | `12px–13px` / `500` | Bắt buộc class `tabular-nums` để số realtime không bị giật cột |
| Metric KPI | `Inter` hoặc `JetBrains Mono` | `20px–24px` / `700` | `tabular-nums`, chiều cao thanh KPI `<= 88px` |

### Tỉ lệ bố cục màn hình điều hành (Desktop `>= 1280px`)
- **Sidebar**: `220px–240px` (có thể thu gọn về `64px`).
- **Top Header**: `48px–56px` (tên trang, trạng thái kết nối WebSocket, bộ chọn UAV/khu vực, nút cảnh báo).
- **Vùng nội dung chính**: Trên `LiveMonitoring`, **Video + Bản đồ** phải chiếm **>= 60% diện tích viewport**. Không để KPI cards đẩy Video/Map xuống dưới nếp gấp màn hình.

---

## 3. Snippet CSS Chuẩn (Tailwind v4 `@theme` & v3 Fallback)

```css
/* Tương thích Tailwind v4 CSS-first (theo wshobson/agents/tailwind-design-system) */
@import "tailwindcss";
@custom-variant dark (&:where(.dark, .dark *));

@theme {
  --color-canvas: #0B1120;
  --color-surface: #111827;
  --color-elevated: #1E293B;
  --color-accent: #2563EB;
  --color-telemetry: #06B6D4;
  --color-status-ok: #10B981;
  --color-status-warn: #F59E0B;
  --color-status-crit: #EF4444;
  --color-status-off: #64748B;
  --font-sans: "Inter", ui-sans-serif, system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, monospace;
}
```

> Nếu Project 2 đang dùng **Tailwind v3**, khai báo các biến CSS trong `:root` / `.dark` ở `index.css` và ánh xạ vào `tailwind.config.ts` (`darkMode: "class"`).

---

## 4. Schema `ui_spec` (Đầu ra bắt buộc của Architect Agent)

Thay vì để AI trả về mô tả tự do tốn token, `ArchitectAgent` chỉ phát sinh JSON nhỏ gọn (~120–180 tokens) theo cấu trúc:

```json
{
  "page": "LiveMonitoring",
  "design_system": {
    "theme": "dark",
    "primary_color": "#2563EB",
    "background": "#0B1120",
    "surface": "#111827",
    "font_ui": "Inter",
    "font_mono": "JetBrains Mono"
  },
  "layout": {
    "type": "ops-split-canvas",
    "sidebar": true,
    "header": true,
    "primary_canvas_ratio": ">=60%"
  },
  "components": [
    "UavStatusCard",
    "LiveVideoPanel",
    "PatrolMap",
    "DetectionEventList",
    "AlertPanel"
  ],
  "states_required": ["loading", "empty", "error", "ws_disconnected"],
  "libraries": ["shadcn/ui", "echarts", "maplibre-gl"],
  "responsive": true,
  "accessibility": true
}
```
