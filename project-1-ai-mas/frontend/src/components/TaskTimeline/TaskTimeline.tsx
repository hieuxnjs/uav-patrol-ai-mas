import React from "react";

const STAGES = [
  { key: "BA", label: "1. BA Analysis", statuses: ["ANALYZING", "WAITING_REQUIREMENT_CONFIRMATION"] },
  { key: "ARCHITECT", label: "2. Architect Design", statuses: ["DESIGNING", "WAITING_DESIGN_APPROVAL"] },
  { key: "DEVELOPER", label: "3. Developer Patch", statuses: ["CODING"] },
  { key: "QA", label: "4. QA / Repair", statuses: ["TESTING", "REPAIRING"] },
  { key: "GATE", label: "5. Human Approval", statuses: ["WAITING_HUMAN_APPROVAL"] },
  { key: "DEPLOY", label: "6. Deploy Demo", statuses: ["DEPLOYING", "COMPLETED"] },
];

const ORDER = [
  "DRAFT",
  "ANALYZING",
  "WAITING_REQUIREMENT_CONFIRMATION",
  "DESIGNING",
  "WAITING_DESIGN_APPROVAL",
  "CODING",
  "TESTING",
  "REPAIRING",
  "WAITING_HUMAN_APPROVAL",
  "DEPLOYING",
  "COMPLETED",
];

export const TaskTimeline: React.FC<{ status: string }> = ({ status }) => {
  const currentIdx = ORDER.indexOf(status);

  return (
    <div className="timeline">
      {STAGES.map((stage) => {
        const isActive = stage.statuses.includes(status);
        const stageMaxIdx = Math.max(...stage.statuses.map((s) => ORDER.indexOf(s)));
        const isDone = currentIdx > stageMaxIdx && status !== "FAILED" && status !== "REJECTED";

        return (
          <div
            key={stage.key}
            className={`timeline-step ${isActive ? "active" : ""} ${isDone ? "done" : ""}`}
          >
            <span className="timeline-dot" />
            <span>{stage.label}</span>
          </div>
        );
      })}
    </div>
  );
};
