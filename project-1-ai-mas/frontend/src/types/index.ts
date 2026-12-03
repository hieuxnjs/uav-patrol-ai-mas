export interface User {
  id: string;
  email: string;
  full_name: string;
  role: "user" | "reviewer" | "admin";
  created_at: string;
}

export interface Project {
  id: string;
  owner_id: string;
  name: string;
  repo_url: string;
  default_branch: string;
  language: string;
  framework: string;
  summary: string;
  glossary: string;
  created_at: string;
}

export interface Task {
  id: string;
  project_id: string;
  created_by: string;
  title: string;
  request: string;
  constraints_json: {
    max_changed_files: number;
    max_repair_attempts: number;
    require_human_approval: boolean;
    test_command_id: string;
  };
  status: string;
  current_node: string;
  repair_count: number;
  error_message: string | null;
  state_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface Artifact {
  id: string;
  task_id: string;
  type: "ba_spec" | "design_plan" | "patch_meta" | "test_report" | "deploy_report" | string;
  version: number;
  content_json: Record<string, unknown>;
  created_by_agent: string;
  created_at: string;
}

export interface PatchRecord {
  id: string;
  task_id: string;
  base_commit: string;
  branch_name: string;
  diff: string;
  changed_files_json: string[];
  status: string;
  attempt: number;
  created_at: string;
}

export interface TestRunRecord {
  id: string;
  task_id: string;
  patch_id: string | null;
  command: string;
  exit_code: number;
  stdout_ref: string;
  stderr_ref: string;
  result_json: {
    status?: string;
    category?: string;
    tests?: { total: number; passed: number; failed: number; skipped: number };
    failures?: Array<{ test: string; category: string; message: string; relevant_stack_lines?: string[] }>;
    bugs?: Array<{
      bug_id: string;
      severity: string;
      category: string;
      description: string;
      suggested_area?: string;
    }>;
    recommendation?: string;
    failure_summary?: string;
    repair_hint?: string;
    evidence?: string;
  };
  duration_ms: number;
  created_at: string;
}

export interface LLMUsageRecord {
  id: string;
  agent_name: string;
  provider: string;
  model: string;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  latency_ms: number;
  status: string;
  retry_count: number;
  created_at: string;
}

export interface TaskUsageSummary {
  task_id: string;
  total_calls: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_tokens: number;
  max_calls_budget: number;
  max_tokens_budget: number;
  records: LLMUsageRecord[];
}

export interface AuditLogRecord {
  id: string;
  actor: string;
  action: string;
  resource_type: string;
  resource_id: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface TaskEvent {
  event: string;
  task_id: string;
  agent: string;
  status: string;
  artifact_id?: string;
  timestamp: string;
}
