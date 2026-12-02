# Phạm vi MVP – AI MAS (Project 1)

## Trong phạm vi MVP
- Đăng nhập & phân quyền cơ bản (Admin, Reviewer, User).
- Tạo Project và cấu hình repository Git + nhánh làm việc.
- Tạo AI Task từ mô tả yêu cầu tự nhiên và theo dõi trạng thái qua WebSocket/Dashboard.
- Pipeline chuẩn 4 vai trò: **BA → Architect → Developer → QA/Repair**.
- Sinh patch dạng unified Git diff có giới hạn `allowed_files` (mặc định 3–8 file).
- Chạy build/test thực tế trong Docker Sandbox với project mẫu (Java Spring Boot Maven/JUnit hoặc Python pytest).
- Repair loop tối đa 3 vòng; fail closed khi hết vòng hoặc gặp lỗi môi trường/schema/budget.
- Human-in-the-loop tại 3 điểm: xác nhận BA (khi có open questions/yêu cầu xác nhận), duyệt thiết kế Architect, duyệt patch trước merge/deploy demo.
- Theo dõi token usage, latency, model/provider theo từng task và theo ngày.

## Ngoài phạm vi MVP
- Điều khiển thiết bị bay UAV thời gian thực hoặc thay thế Vision Worker.
- Tự động merge/deploy production không qua phê duyệt con người.
- Agent tự sinh Agent mới hoặc vòng lặp sửa lỗi vô hạn.
- Refactor hàng trăm file cùng lúc.
