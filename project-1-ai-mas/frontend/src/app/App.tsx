import React, { useEffect, useState } from "react";
import { LoginPage } from "../pages/LoginPage";
import { ProjectDetailPage } from "../pages/ProjectDetailPage";
import { ProjectsPage } from "../pages/ProjectsPage";
import { TaskDetailPage } from "../pages/TaskDetailPage";
import { api, getStoredToken, setStoredToken } from "../services/api";
import type { User } from "../types";

export const App: React.FC = () => {
  const [user, setUser] = useState<User | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setCheckingAuth(false);
      return;
    }
    api
      .me()
      .then(setUser)
      .catch(() => setStoredToken(null))
      .finally(() => setCheckingAuth(false));
  }, []);

  if (checkingAuth) {
    return <div className="container">Loading...</div>;
  }

  if (!user) {
    return <LoginPage onAuthenticated={setUser} />;
  }

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setSelectedProjectId(null);
    setSelectedTaskId(null);
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" onClick={() => { setSelectedTaskId(null); setSelectedProjectId(null); }}>
          <strong>AI MAS</strong> <span className="muted">Project 1 · Multi-Agent Dev Console</span>
        </div>
        <div className="topbar-right">
          <span className="muted">{user.email} ({user.role})</span>
          <button className="btn-secondary" onClick={logout}>Sign Out</button>
        </div>
      </header>

      <main className="container">
        {selectedTaskId ? (
          <TaskDetailPage taskId={selectedTaskId} onBack={() => setSelectedTaskId(null)} />
        ) : selectedProjectId ? (
          <ProjectDetailPage
            projectId={selectedProjectId}
            onBack={() => setSelectedProjectId(null)}
            onSelectTask={setSelectedTaskId}
          />
        ) : (
          <ProjectsPage onSelectProject={setSelectedProjectId} />
        )}
      </main>
    </div>
  );
};
export default App;
