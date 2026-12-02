import React, { useState } from "react";
import { api, setStoredToken } from "../services/api";
import type { User } from "../types";

export const LoginPage: React.FC<{ onAuthenticated: (user: User) => void }> = ({ onAuthenticated }) => {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("reviewer@example.com");
  const [password, setPassword] = useState("demo12345");
  const [fullName, setFullName] = useState("Demo Reviewer");
  const [role, setRole] = useState<"user" | "reviewer" | "admin">("reviewer");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res =
        mode === "login"
          ? await api.login({ email, password })
          : await api.register({ email, password, full_name: fullName, role });
      setStoredToken(res.access_token);
      onAuthenticated(res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-wrapper">
      <div className="card auth-card">
        <h2>AI MAS — Project 1</h2>
        <p className="muted">Multi-Agent Software Development Platform (LangGraph + Docker Sandbox)</p>
        <form onSubmit={handleSubmit} className="stack">
          <label>
            Email
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>
          {mode === "register" && (
            <>
              <label>
                Full Name
                <input value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </label>
              <label>
                Role
                <select value={role} onChange={(e) => setRole(e.target.value as "user" | "reviewer" | "admin")}>
                  <option value="user">User (Project Owner)</option>
                  <option value="reviewer">Reviewer</option>
                  <option value="admin">Administrator</option>
                </select>
              </label>
            </>
          )}
          {error && <div className="alert-danger">{error}</div>}
          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? "Processing..." : mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>
        <button className="btn-link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "Need an account? Register" : "Already have an account? Sign In"}
        </button>
      </div>
    </div>
  );
};
