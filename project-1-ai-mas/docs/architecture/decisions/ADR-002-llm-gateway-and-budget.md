# ADR-002: LLM Gateway, Free-tier Routing & Token Budget

- **Bối cảnh**: Nhóm dùng các API miễn phí (Gemini, Groq, OpenRouter free variants, Ollama local) có giới hạn RPM/RPD/TPM.
- **Quyết định**: Tách lớp `LLMGateway` dùng alias logic (`ba`, `architect`, `developer`, `qa`). Model ID đọc từ env, không hardcode. Áp dụng hard budget (`max_calls=12`, `max_total_tokens=18000`), `allow_paid_fallback=false`, cache kết quả theo hash nội dung + prompt version.
- **Hệ quả**: Đổi provider không sửa code Agent; fail-closed khi chạm quota hoặc 401/403.
