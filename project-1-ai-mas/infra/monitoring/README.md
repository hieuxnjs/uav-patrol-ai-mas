# Observability & Monitoring

AI MAS records structured JSON logs (bound by `task_id`), `LLMUsage` records (provider, model, prompt/completion/total tokens, latency, status, retry_count), and `AuditLog` entries in the primary database.
