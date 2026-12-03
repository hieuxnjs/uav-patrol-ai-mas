import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Project } from "../types";

export const ProjectsPage: React.FC<{ onSelectProject: (id: string) => void }> = ({ onSelectProject }) => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [name, setName] = useState("");
  const [repoUrl, setRepoUrl] = useState("");
  const [branch, setBranch] = useState("main");
  const [language, setLanguage] = useState("java");
  const [framework, setFramework] = useState("spring-boot");
  const [summary, setSummary] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    try {
      setProjects(await api.listProjects());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load projects");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const p = await api.createProject({
        name,
        repo_url: repoUrl,
        default_branch: branch,
        language,
        framework,
        summary,
      });
      setName("");
      setRepoUrl("");
      setSummary("");
      setProjects((prev) => [p, ...prev]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    }
  };

  return (
    <div className="grid-two">
      <div className="card">
        <h3>Projects ({projects.length})</h3>
        {projects.length === 0 && <p className="muted">No projects yet. Create one or run seed_demo_project.py.</p>}
        <div className="stack">
          {projects.map((p) => (
            <div key={p.id} className="list-item" onClick={() => onSelectProject(p.id)}>
              <div>
                <strong>{p.name}</strong>
                <div className="muted">
                  {p.language} / {p.framework} · branch: <code>{p.default_branch}</code>
                </div>
                <div className="muted small">{p.repo_url}</div>
              </div>
              <button className="btn-secondary">Open →</button>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h3>Create Project</h3>
        <form onSubmit={handleCreate} className="stack">
          <label>
            Project Name
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Orders Service" required />
          </label>
          <label>
            Git Repository URL or Local Path
            <input
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              placeholder="/path/to/repo or https://github.com/..."
              required
            />
          </label>
          <div className="row-2">
            <label>
              Default Branch
              <input value={branch} onChange={(e) => setBranch(e.target.value)} required />
            </label>
            <label>
              Language
              <select
                value={language}
                onChange={(e) => {
                  const nextLang = e.target.value;
                  setLanguage(nextLang);
                  if (nextLang === "java") setFramework("spring-boot");
                  else if (nextLang === "typescript") setFramework("react");
                  else if (nextLang === "python") setFramework("fastapi");
                }}
              >
                <option value="java">Java (Maven / Spring Boot)</option>
                <option value="typescript">TypeScript (React / Vite)</option>
                <option value="python">Python (pytest / FastAPI)</option>
              </select>
            </label>
          </div>
          <label>
            Framework
            <input value={framework} onChange={(e) => setFramework(e.target.value)} />
          </label>
          <label>
            Architecture / Project Summary
            <textarea value={summary} onChange={(e) => setSummary(e.target.value)} rows={3} />
          </label>
          {error && <div className="alert-danger">{error}</div>}
          <button type="submit" className="btn-primary">
            Create Project
          </button>
        </form>
      </div>
    </div>
  );
};
