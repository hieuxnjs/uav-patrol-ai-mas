import React, { useCallback, useEffect, useState } from "react";
import { AgentStatus } from "../components/AgentStatus/AgentStatus";
import { DiffViewer } from "../components/DiffViewer/DiffViewer";
import { TaskTimeline } from "../components/TaskTimeline/TaskTimeline";
import { TestReport } from "../components/TestReport/TestReport";
import { TokenUsage } from "../components/TokenUsage/TokenUsage";
import { useTaskWebSocket } from "../hooks/useTaskWebSocket";
import { api } from "../services/api";
import type { Artifact, AuditLogRecord, PatchRecord, Task, TaskUsageSummary, TestRunRecord } from "../types";

export const TaskDetailPage: React.FC<{ taskId: string; onBack: () => void }> = ({ taskId, onBack }) => {
  const [task, setTask] = useState<Task | null>(null);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [patches, setPatches] = useState<PatchRecord[]>([]);
  const [testRuns, setTestRuns] = useState<TestRunRecord[]>([]);
  const [usage, setUsage] = useState<TaskUsageSummary | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogRecord[]>([]);
  const [comment, setComment] = useState("");
  const [actionBusy, setActionBusy] = useState(false);
  const [error, setError] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [t, a, p, tr, u, al] = await Promise.all([
        api.getTask(taskId),
        api.listArtifacts(taskId),
        api.listDiffs(taskId),
        api.listTestRuns(taskId),
        api.getTaskUsage(taskId),
        api.listAuditLogs(taskId),
      ]);
      setTask(t);
      setArtifacts(a);
      setPatches(p);
      setTestRuns(tr);
      setUsage(u);
      setAuditLogs(al);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load task");
    }
  }, [taskId]);

  const { connected } = useTaskWebSocket(taskId, loadAll);

  useEffect(() => {
    loadAll();
    const timer = setInterval(loadAll, 3000);
    return () => clearInterval(timer);
  }, [loadAll]);

  const runAction = async (fn: () => Promise<Task>) => {
    setActionBusy(true);
    setError("");
    try {
      await fn();
      setComment("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setActionBusy(false);
    }
  };

  if (!task) {
    return <div className="card">Loading task... {error && <div className="alert-danger">{error}</div>}</div>;
  }

  const baArtifact = [...artifacts].reverse().find((a) => a.type === "ba_spec");
  const archArtifact = [...artifacts].reverse().find((a) => a.type === "design_plan");
  const deployArtifact = [...artifacts].reverse().find((a) => a.type === "deploy_report");

  return (
    <div className="stack">
      <div className="page-header">
        <button className="btn-secondary" onClick={onBack}>
          ← Back to Project
        </button>
        <div>
          <h2>{task.title}</h2>
          <div className="muted">{task.request}</div>
        </div>
      </div>

      <TaskTimeline status={task.status} />
      <AgentStatus task={task} wsConnected={connected} />

      {error && <div className="alert-danger">{error}</div>}

      {/* Human-in-the-loop Gate 1: BA Confirmation */}
      {task.status === "WAITING_REQUIREMENT_CONFIRMATION" && (
        <div className="card gate-card">
          <h3>Gate 1: Confirm BA Requirements</h3>
          <p className="muted">Review User Stories, Acceptance Criteria, and Open Questions before Architect runs.</p>
          {Array.isArray(baArtifact?.content_json?.open_questions) &&
            (baArtifact.content_json.open_questions as string[]).length > 0 && (
              <div className="alert-info">
                <strong>Clarifications needed ({String(baArtifact.content_json.status || "OPEN_QUESTIONS")}):</strong>
                <ul>
                  {(baArtifact.content_json.open_questions as string[]).map((q, i) => (
                    <li key={i}>{q}</li>
                  ))}
                </ul>
              </div>
            )}
          <textarea
            placeholder="Optional clarifications or answers to open_questions..."
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            rows={2}
          />
          <div className="row-actions">
            <button
              className="btn-primary"
              disabled={actionBusy}
              onClick={() => runAction(() => api.confirmRequirements(taskId, true, comment))}
            >
              {actionBusy ? "Running Architect..." : "Confirm Requirements → Run Architect"}
            </button>
            <button
              className="btn-danger"
              disabled={actionBusy}
              onClick={() => runAction(() => api.rejectTask(taskId, comment || "Rejected at BA gate"))}
            >
              Reject
            </button>
          </div>
        </div>
      )}

      {/* Human-in-the-loop Gate 2: Architect Design Approval */}
      {task.status === "WAITING_DESIGN_APPROVAL" && (
        <div className="card gate-card">
          <h3>Gate 2: Approve Technical Plan & File Scope</h3>
          <p className="muted">Verify allowed_files and implementation steps before Developer writes patches.</p>
          <textarea
            placeholder="Optional review comment..."
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            rows={2}
          />
          <div className="row-actions">
            <button
              className="btn-primary"
              disabled={actionBusy}
              onClick={() => runAction(() => api.approveDesign(taskId, true, comment))}
            >
              {actionBusy ? "Running Developer & QA..." : "Approve Design → Run Developer & QA"}
            </button>
            <button
              className="btn-danger"
              disabled={actionBusy}
              onClick={() => runAction(() => api.rejectTask(taskId, comment || "Rejected at Design gate"))}
            >
              Reject
            </button>
          </div>
        </div>
      )}

      {/* Human-in-the-loop Gate 3: Final Diff & Test Approval */}
      {task.status === "WAITING_HUMAN_APPROVAL" && (
        <div className="card gate-card">
          <h3>Gate 3: Human Approval (Merge / Deploy Demo)</h3>
          <p className="muted">Tests passed in sandbox. Inspect the unified diff below before approving commit & deploy.</p>
          <textarea
            placeholder="Approval / rejection comment..."
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            rows={2}
          />
          <div className="row-actions">
            <button
              className="btn-primary"
              disabled={actionBusy}
              onClick={() => runAction(() => api.approvePatch(taskId, comment || "Approved"))}
            >
              {actionBusy ? "Deploying..." : "Approve & Commit / Deploy Demo"}
            </button>
            <button
              className="btn-danger"
              disabled={actionBusy}
              onClick={() => runAction(() => api.rejectTask(taskId, comment || "Rejected at Human Approval gate"))}
            >
              Reject Patch
            </button>
          </div>
        </div>
      )}

      {deployArtifact && (
        <div className="card alert-ok">
          <strong>Deploy Demo Completed:</strong>{" "}
          <code>{JSON.stringify(deployArtifact.content_json)}</code>
        </div>
      )}

      <div className="grid-two">
        <div className="card">
          <h3>BA Specification</h3>
          {baArtifact ? (
            <pre className="json-box">{JSON.stringify(baArtifact.content_json, null, 2)}</pre>
          ) : (
            <span className="muted">Pending...</span>
          )}
        </div>
        <div className="card">
          <h3>Architect Technical Plan</h3>
          {archArtifact ? (
            <pre className="json-box">{JSON.stringify(archArtifact.content_json, null, 2)}</pre>
          ) : (
            <span className="muted">Pending...</span>
          )}
        </div>
      </div>

      <DiffViewer patches={patches} />
      <TestReport runs={testRuns} />
      <TokenUsage usage={usage} />

      <div className="card">
        <h3>Audit Log ({auditLogs.length})</h3>
        <div className="stack">
          {auditLogs.map((log) => (
            <div key={log.id} className="audit-row">
              <span><code>{log.action}</code> by <strong>{log.actor}</strong></span>
              <span className="muted small">{new Date(log.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
