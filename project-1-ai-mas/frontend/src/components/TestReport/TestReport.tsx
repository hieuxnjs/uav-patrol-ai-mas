import React from "react";
import type { TestRunRecord } from "../../types";

export const TestReport: React.FC<{ runs: TestRunRecord[] }> = ({ runs }) => {
  if (runs.length === 0) {
    return <div className="card muted">No sandbox test runs yet.</div>;
  }

  const latest = runs[0];
  const r = latest.result_json;
  const counts = r.tests || { total: 0, passed: 0, failed: 0, skipped: 0 };

  return (
    <div className="card">
      <div className="card-header">
        <h3>Sandbox Test Report ({runs.length} run{runs.length > 1 ? "s" : ""})</h3>
        <span className={`badge ${latest.exit_code === 0 ? "badge-ok" : "badge-danger"}`}>
          exit_code={latest.exit_code} ({r.status || (latest.exit_code === 0 ? "passed" : "failed")})
        </span>
      </div>
      <div className="meta-row">
        <span>Command: <code>{latest.command}</code></span>
        <span>Duration: {latest.duration_ms} ms</span>
        <span>Total: {counts.total} | Passed: {counts.passed} | Failed: {counts.failed}</span>
        {r.recommendation && <span>Recommendation: <code>{r.recommendation}</code></span>}
      </div>
      {r.failure_summary && <div className="alert-danger">{r.failure_summary}</div>}
      {r.bugs && r.bugs.length > 0 && (
        <div className="failures-list">
          {r.bugs.map((b, idx) => (
            <div key={idx} className="failure-item">
              <strong>[{b.severity}] {b.bug_id}</strong> ({b.category}): {b.description}
              {b.suggested_area && <div className="muted small">Suggested area: <code>{b.suggested_area}</code></div>}
            </div>
          ))}
        </div>
      )}
      {r.repair_hint && (
        <div className="alert-info">
          <strong>Repair hint:</strong> {r.repair_hint}
        </div>
      )}
      {r.failures && r.failures.length > 0 && (
        <div className="failures-list">
          {r.failures.map((f, idx) => (
            <div key={idx} className="failure-item">
              <strong>{f.test}</strong> ({f.category}): {f.message}
              {f.relevant_stack_lines && f.relevant_stack_lines.length > 0 && (
                <pre className="log-box">{f.relevant_stack_lines.join("\n")}</pre>
              )}
            </div>
          ))}
        </div>
      )}
      {(latest.stdout_ref || latest.stderr_ref) && (
        <details>
          <summary>Raw Sandbox Output</summary>
          <pre className="log-box">{`${latest.stdout_ref}\n${latest.stderr_ref}`.trim()}</pre>
        </details>
      )}
    </div>
  );
};
