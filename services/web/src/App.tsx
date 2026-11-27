import { useEffect, useState, FormEvent } from "react";
import { DeploymentRecord, Environment } from "./types";

const API_BASE = "/api/v1";

export function App() {
  const [records, setRecords] = useState<DeploymentRecord[]>([]);
  const [filterEnv, setFilterEnv] = useState<string>("");
  const [service, setService] = useState<string>("");
  const [environment, setEnvironment] = useState<Environment>("prod");
  const [version, setVersion] = useState<string>("v1.0.0");
  const [commitSha, setCommitSha] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const fetchDeployments = async (env: string) => {
    try {
      const query = env ? `?environment=${encodeURIComponent(env)}` : "";
      const res = await fetch(`${API_BASE}/deployments${query}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: DeploymentRecord[] = await res.json();
      setRecords(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load deployments");
    }
  };

  useEffect(() => {
    void fetchDeployments(filterEnv);
  }, [filterEnv]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const res = await fetch(`${API_BASE}/deployments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          service,
          environment,
          version,
          commit_sha: commitSha,
        }),
      });
      if (!res.ok) throw new Error(`Validation failed (${res.status})`);
      setService("");
      setCommitSha("");
      await fetchDeployments(filterEnv);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register deployment");
    }
  };

  return (
    <main style={{ maxWidth: 960, margin: "2.5rem auto", padding: "0 1.25rem" }}>
      <header style={{ marginBottom: "2rem", borderBottom: "1px solid #1e293b", paddingBottom: "1rem" }}>
        <h1 style={{ margin: 0, fontSize: "1.75rem" }}>NimbusOps Deployment & Telemetry Registry</h1>
        <p style={{ color: "#94a3b8", marginTop: "0.5rem" }}>
          AWS ECS Fargate Control Plane · Region: <code>ap-northeast-1</code>
        </p>
      </header>

      {error && (
        <div style={{ background: "#7f1d1d", padding: "0.75rem 1rem", borderRadius: 6, marginBottom: "1.5rem" }}>
          {error}
        </div>
      )}

      <section style={{ background: "#1e293b", padding: "1.25rem", borderRadius: 8, marginBottom: "2rem" }}>
        <h2 style={{ marginTop: 0, fontSize: "1.1rem" }}>Register Container Rollout</h2>
        <form onSubmit={handleSubmit} style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
          <input
            placeholder="Service name (e.g. auth-proxy)"
            value={service}
            onChange={(e) => setService(e.target.value)}
            required
          />
          <select value={environment} onChange={(e) => setEnvironment(e.target.value as Environment)}>
            <option value="prod">prod</option>
            <option value="staging">staging</option>
            <option value="dev">dev</option>
          </select>
          <input
            placeholder="Version (v1.2.0)"
            value={version}
            onChange={(e) => setVersion(e.target.value)}
            required
          />
          <input
            placeholder="Commit SHA (7+ chars)"
            value={commitSha}
            onChange={(e) => setCommitSha(e.target.value)}
            required
          />
          <button type="submit">Record Rollout</button>
        </form>
      </section>

      <section>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
          <h2 style={{ margin: 0, fontSize: "1.1rem" }}>Active Service Rollouts</h2>
          <select value={filterEnv} onChange={(e) => setFilterEnv(e.target.value)}>
            <option value="">All Environments</option>
            <option value="prod">prod</option>
            <option value="staging">staging</option>
            <option value="dev">dev</option>
          </select>
        </div>

        <table style={{ width: "100%", borderCollapse: "collapse", background: "#1e293b", borderRadius: 8 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid #334155" }}>
              <th style={{ padding: "0.75rem" }}>ID</th>
              <th style={{ padding: "0.75rem" }}>Service</th>
              <th style={{ padding: "0.75rem" }}>Env</th>
              <th style={{ padding: "0.75rem" }}>Version</th>
              <th style={{ padding: "0.75rem" }}>Commit</th>
              <th style={{ padding: "0.75rem" }}>Status</th>
            </tr>
          </thead>
          <tbody>
            {records.map((rec) => (
              <tr key={rec.id} style={{ borderBottom: "1px solid #0f172a" }}>
                <td style={{ padding: "0.75rem" }}><code>{rec.id}</code></td>
                <td style={{ padding: "0.75rem" }}>{rec.service}</td>
                <td style={{ padding: "0.75rem" }}>{rec.environment}</td>
                <td style={{ padding: "0.75rem" }}>{rec.version}</td>
                <td style={{ padding: "0.75rem" }}><code>{rec.commit_sha}</code></td>
                <td style={{ padding: "0.75rem", color: "#4ade80" }}>{rec.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}
