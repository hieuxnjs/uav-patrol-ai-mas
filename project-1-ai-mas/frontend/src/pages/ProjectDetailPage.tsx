import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Project, Task } from "../types";

export const ProjectDetailPage: React.FC<{
  projectId: string;
  onBack: () => void;
  onSelectTask: (taskId: string) => void;
}> = ({ projectId, onBack, onSelectTask }) => {
  const [project, setProject] = useState<Project | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [maxFiles, setMaxFiles] = useState(5);
  const [maxRepairs, setMaxRepairs] = useState(3);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = async () => {
    try {
      const [p, t] = await Promise.all([api.getProject(projectId), api.listProjectTasks(projectId)]);
      setProject(p);
      setTasks(t);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load project");
    }
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const task = await api.createTask(projectId, {
        title,
        description,
        constraints: {
          max_changed_files: maxFiles,
          max_repair_attempts: maxRepairs,
          require_human_approval: true,
        },
      });
      onSelectTask(task.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create task");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="stack">
      <div className="page-header">
        <button className="btn-secondary" onClick={onBack}>
          ← Back to Projects
        </button>
        {project && (
          <div>
            <h2>{project.name}</h2>
            <div className="muted">
              {project.language}/{project.framework} · <code>{project.repo_url}</code>
            </div>
          </div>
        )}
      </div>

      <div className="grid-two">
        <div className="card">
          <h3>Tasks ({tasks.length})</h3>
          {tasks.length === 0 && <p className="muted">No tasks yet.</p>}
          <div className="stack">
            {tasks.map((t) => (
              <div key={t.id} className="list-item" onClick={() => onSelectTask(t.id)}>
                <div>
                  <strong>{t.title}</strong>
                  <div className="muted small">
                    Status: <span className="badge badge-info">{t.status}</span> · Repair: {t.repair_count}
                  </div>
                </div>
                <button className="btn-secondary">Inspect →</button>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3>New AI Task</h3>
          <form onSubmit={handleCreateTask} className="stack">
            <label>
              Task Title
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Thêm kiểm tra quyền tạo đơn hàng"
                required
              />
            </label>
            <label>
              Requirement Description
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Buyer chỉ được tạo đơn từ giỏ hàng của chính mình..."
                rows={4}
                required
              />
            </label>
            <div className="row-2">
              <label>
                Max Changed Files (1–12)
                <input
                  type="number"
                  min={1}
                  max={12}
                  value={maxFiles}
                  onChange={(e) => setMaxFiles(Number(e.target.value))}
                />
              </label>
              <label>
                Max Repair Loops (0–3)
                <input
                  type="number"
                  min={0}
                  max={3}
                  value={maxRepairs}
                  onChange={(e) => setMaxRepairs(Number(e.target.value))}
                />
              </label>
            </div>
            {error && <div className="alert-danger">{error}</div>}
            <button type="submit" className="btn-primary" disabled={submitting}>
              {submitting ? "Launching Agents..." : "Create & Run Task"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
