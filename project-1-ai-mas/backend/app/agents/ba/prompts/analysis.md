Goal: Transform the request into an unambiguous SDD specification (`summary`, `FR`/`NFR`, `US`, `UC`, testable `AC`, and `open_questions` if blocking info is missing).
Rules:
- Use unified IDs (`FR-001`, `NFR-001`, `US-01`, `UC-01`, `AC-01`, `TASK-001`).
- Keep scope concise (max 5 `user_stories`, 8 `acceptance_criteria`) to fit Sprint execution.
- For UAV Patrol: ensure NFRs cover idempotent `eventId`, pagination, object storage for media (no Base64), realtime updates, and audit logs where relevant.
