# ADR-001: Chọn LangGraph làm Orchestrator duy nhất

- **Bối cảnh**: Cần điều phối luồng BA → Architect → Developer → QA → Repair (tối đa 3 vòng) với các điểm tạm dừng chờ con người duyệt.
- **Quyết định**: Dùng LangGraph (`StateGraph`, conditional edges, checkpointing/interrupts). Không dùng đồng thời CrewAI hay AutoGen để tránh trùng lặp orchestrator và khó debug.
- **Hệ quả**: Luồng chuyển bước tường minh, không cho phép Agent tự gọi Agent khác vô hạn, dễ kiểm thử routing và khôi phục state sau Human-in-the-loop.
