import React from "react";
import type { TaskUsageSummary } from "../../types";

export const TokenUsage: React.FC<{ usage: TaskUsageSummary | null }> = ({ usage }) => {
  if (!usage) return null;
  const pct = Math.min(100, Math.round((usage.total_tokens / Math.max(1, usage.max_tokens_budget)) * 100));

  return (
    <div className="card">
      <div className="card-header">
        <h3>Token & Quota Telemetry</h3>
        <span>
          Calls: {usage.total_calls} / {usage.max_calls_budget} | Tokens: {usage.total_tokens} /{" "}
          {usage.max_tokens_budget} ({pct}%)
        </span>
      </div>
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${pct}%` }} />
      </div>
      {usage.records.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Agent</th>
              <th>Provider</th>
              <th>Model</th>
              <th>In</th>
              <th>Out</th>
              <th>Total</th>
              <th>Latency</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {usage.records.map((rec) => (
              <tr key={rec.id}>
                <td>{rec.agent_name}</td>
                <td>{rec.provider}</td>
                <td><code>{rec.model}</code></td>
                <td>{rec.input_tokens}</td>
                <td>{rec.output_tokens}</td>
                <td>{rec.total_tokens}</td>
                <td>{rec.latency_ms} ms</td>
                <td>{rec.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
};
