import React from "react";
import type { Task } from "../../types";

export const AgentStatus: React.FC<{ task: Task; wsConnected: boolean }> = ({ task, wsConnected }) => {
  const isError = task.status === "FAILED" || task.status === "BUDGET_EXHAUSTED" || task.status === "REJECTED";
  const maxRepairs = task.constraints_json?.max_repair_attempts ?? 3;

  return (
    <div className="card status-bar">
      <div className="status-row">
        <div>
          <span className="muted">Status:</span>{" "}
          <span className={`badge ${isError ? "badge-danger" : task.status === "COMPLETED" ? "badge-ok" : "badge-info"}`}>
            {task.status}
          </span>
        </div>
        <div>
          <span className="muted">Current Node:</span> <code>{task.current_node}</code>
        </div>
        <div>
          <span className="muted">Repair Loops:</span>{" "}
          <strong>
            {task.repair_count} / {maxRepairs}
          </strong>
        </div>
        <div>
          <span className={`ws-dot ${wsConnected ? "online" : ""}`} />{" "}
          <span className="muted">{wsConnected ? "Live WS" : "Polling"}</span>
        </div>
      </div>
      {task.error_message && <div className="alert-danger">{task.error_message}</div>}
    </div>
  );
};
