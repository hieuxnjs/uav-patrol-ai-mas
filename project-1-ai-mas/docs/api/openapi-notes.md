# API v1 Notes

## Auth
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`

## Projects & Tasks
- `POST /api/v1/projects`
- `GET /api/v1/projects`
- `GET /api/v1/projects/{project_id}`
- `POST /api/v1/projects/{project_id}/tasks`
- `GET /api/v1/projects/{project_id}/tasks`
- `GET /api/v1/tasks/{task_id}`
- `GET /api/v1/tasks/{task_id}/artifacts`
- `GET /api/v1/tasks/{task_id}/diff`
- `GET /api/v1/tasks/{task_id}/test-runs`
- `GET /api/v1/tasks/{task_id}/usage`
- `GET /api/v1/tasks/{task_id}/audit-logs`

## Human-in-the-loop Decisions
- `POST /api/v1/tasks/{task_id}/confirm-requirements`
- `POST /api/v1/tasks/{task_id}/approve-design`
- `POST /api/v1/tasks/{task_id}/approve`
- `POST /api/v1/tasks/{task_id}/reject`

## Realtime & Telemetry
- `WS /ws/tasks/{task_id}`
- `GET /api/v1/usage/summary`
