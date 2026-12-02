# ADR-003: Docker Sandbox & Git Patch Safety

- **Bối cảnh**: Mã nguồn sinh bởi AI có thể gây lỗi hoặc chứa hành vi nguy hiểm; repo có thể chứa prompt injection.
- **Quyết định**: Mọi lệnh build/test chạy qua `CommandPolicy` allowlist trong Docker container (`--network=none`, không `--privileged`, không mount `/var/run/docker.sock`, non-root user, giới hạn CPU/RAM/PIDs/timeout). Patch bị từ chối nếu chạm ngoài `allowed_files` hoặc sửa `.env`/secrets.
- **Hệ quả**: Bảo vệ máy host, kiểm soát chặt phạm vi thay đổi trước khi Human Approval.
