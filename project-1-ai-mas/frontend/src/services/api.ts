import type {
  Artifact,
  AuditLogRecord,
  PatchRecord,
  Project,
  Task,
  TaskUsageSummary,
  TestRunRecord,
  User,
} from "../types";

const API_BASE = "/api/v1";
const TOKEN_KEY = "ai_mas_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  register: (data: { email: string; password: string; full_name: string; role: string }) =>
    request<{ access_token: string; user: User }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  login: (data: { email: string; password: string }) =>
    request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  me: () => request<User>("/auth/me"),

  listProjects: () => request<Project[]>("/projects"),
  createProject: (data: Partial<Project>) =>
    request<Project>("/projects", { method: "POST", body: JSON.stringify(data) }),
  getProject: (id: string) => request<Project>(`/projects/${id}`),

  listProjectTasks: (projectId: string) => request<Task[]>(`/projects/${projectId}/tasks`),
  createTask: (
    projectId: string,
    data: {
      title: string;
      description: string;
      constraints: { max_changed_files: number; max_repair_attempts: number; require_human_approval: boolean };
    }
  ) => request<Task>(`/projects/${projectId}/tasks`, { method: "POST", body: JSON.stringify(data) }),

  getTask: (taskId: string) => request<Task>(`/tasks/${taskId}`),
  listArtifacts: (taskId: string) => request<Artifact[]>(`/tasks/${taskId}/artifacts`),
  listDiffs: (taskId: string) => request<PatchRecord[]>(`/tasks/${taskId}/diff`),
  listTestRuns: (taskId: string) => request<TestRunRecord[]>(`/tasks/${taskId}/test-runs`),
  getTaskUsage: (taskId: string) => request<TaskUsageSummary>(`/tasks/${taskId}/usage`),
  listAuditLogs: (taskId: string) => request<AuditLogRecord[]>(`/tasks/${taskId}/audit-logs`),

  confirmRequirements: (taskId: string, approved: boolean, clarifications: string) =>
    request<Task>(`/tasks/${taskId}/confirm-requirements`, {
      method: "POST",
      body: JSON.stringify({ approved, clarifications }),
    }),

  approveDesign: (taskId: string, approved: boolean, comment: string) =>
    request<Task>(`/tasks/${taskId}/approve-design`, {
      method: "POST",
      body: JSON.stringify({ approved, comment }),
    }),

  approvePatch: (taskId: string, comment: string) =>
    request<Task>(`/tasks/${taskId}/approve`, {
      method: "POST",
      body: JSON.stringify({ comment }),
    }),

  rejectTask: (taskId: string, comment: string) =>
    request<Task>(`/tasks/${taskId}/reject`, {
      method: "POST",
      body: JSON.stringify({ comment }),
    }),
};
