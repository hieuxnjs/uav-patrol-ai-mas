import React from "react";
import type { PatchRecord } from "../../types";

export const DiffViewer: React.FC<{ patches: PatchRecord[] }> = ({ patches }) => {
  if (patches.length === 0) {
    return <div className="card muted">No patches generated yet.</div>;
  }

  const latest = patches[0];
  const lines = latest.diff.split("\n");

  return (
    <div className="card">
      <div className="card-header">
        <h3>Unified Diff (Attempt #{latest.attempt})</h3>
        <span className={`badge ${latest.status === "applied" ? "badge-ok" : "badge-danger"}`}>
          {latest.status}
        </span>
      </div>
      <div className="meta-row">
        <span>Branch: <code>{latest.branch_name}</code></span>
        <span>Base Commit: <code>{latest.base_commit.slice(0, 8)}</code></span>
        <span>Changed Files ({latest.changed_files_json.length}): {latest.changed_files_json.join(", ")}</span>
      </div>
      <pre className="diff-block">
        {lines.map((line, i) => {
          let cls = "diff-ctx";
          if (line.startsWith("+") && !line.startsWith("+++")) cls = "diff-add";
          else if (line.startsWith("-") && !line.startsWith("---")) cls = "diff-del";
          else if (line.startsWith("@@")) cls = "diff-hunk";
          return (
            <div key={i} className={cls}>
              {line}
            </div>
          );
        })}
      </pre>
    </div>
  );
};
