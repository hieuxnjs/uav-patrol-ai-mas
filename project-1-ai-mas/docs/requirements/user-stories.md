# User Stories Cốt Lõi (FR-01 .. FR-12)

- **FR-01**: As a User/Reviewer/Admin, I want to register and login with JWT authentication, so that task actions and approvals are audited by actor.
- **FR-02**: As a Project Owner, I want to create a project and link a Git repository and default branch, so that AI tasks run on an isolated branch.
- **FR-03**: As a Project Owner, I want to submit an AI task with constraints (`max_changed_files`, `max_repair_attempts`), so that changes stay bounded.
- **FR-04/FR-05**: As a User, I want BA Agent to produce structured User Stories, Acceptance Criteria, and Open Questions, and pause for my confirmation before Architect runs.
- **FR-06**: As a Reviewer, I want Architect Agent to produce a technical plan with `allowed_files` and `forbidden_files` and require my approval before coding.
- **FR-07**: As a Developer Agent, I want to inspect relevant repository files and output a small unified Git diff strictly within `allowed_files`.
- **FR-08/FR-09**: As a QA Agent, I want build/test commands executed in an isolated sandbox and up to 3 repair iterations on test/compile failures.
- **FR-10/FR-12**: As a Reviewer, I want to inspect the unified diff and test report, then Approve (commit/merge/deploy demo + health check) or Reject with a reason.
- **FR-11**: As an Administrator, I want full logs of AgentRun, LLMUsage (tokens, latency, model, provider), and AuditLog per task.
