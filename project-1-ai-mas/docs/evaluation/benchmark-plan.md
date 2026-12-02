# Kế hoạch Benchmark & Đánh giá (Section 13)

## Bộ kịch bản demo tối thiểu (8 kịch bản)
1. Yêu cầu rõ và nhỏ -> BA -> Architect -> Developer -> QA pass -> Human approve -> Deploy demo.
2. Yêu cầu thiếu thông tin -> BA sinh `open_questions` -> Pause chờ user confirm.
3. Lỗi compile sau patch -> QA phân loại `compile_error` -> Repair sửa và pass.
4. Test fail sau 3 vòng -> Workflow dừng `FAILED`, không deploy.
5. Patch vượt `allowed_files` -> Từ chối apply patch (`scope_violation`).
6. Provider trả 429 -> Gateway tôn trọng `Retry-After` / fallback miễn phí, không lặp vô hạn.
7. Người dùng Reject -> Trạng thái `REJECTED`, không merge/deploy, lưu lý do.
8. Người dùng Approve -> Tạo commit trên nhánh, merge/deploy demo và chạy health check.

## Thí nghiệm so sánh
So sánh Single-Agent vs Multi-Agent (BA/Architect/Developer/QA) trên 10-20 task mẫu (chạy 3-5 lần/task) đo:
- Task completion rate, Test pass rate, Repair success rate
- Average LLM calls/task, Average tokens/task, Median & p95 Latency
- Human rejection rate & Quota exhaustion count
