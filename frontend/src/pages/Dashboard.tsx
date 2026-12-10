import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import type { SessionSummary, SkillProfile } from "../api";

export function Dashboard() {
  const [profile, setProfile] = useState<SkillProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [history, setHistory] = useState<SessionSummary[]>([]);

  useEffect(() => {
    api
      .skills("local")
      .then(setProfile)
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load skills"));
    api.sessions("local").then(setHistory).catch(() => undefined);
  }, []);

  async function markDone(drillId: string) {
    setBusy(drillId);
    try {
      const next = await api.completeDrill(drillId, "local");
      setProfile(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not complete drill");
    } finally {
      setBusy(null);
    }
  }

  if (error && !profile) {
    return (
      <div className="section">
        <p className="error">{error}</p>
        <Link to="/setup">Start a session</Link>
      </div>
    );
  }

  if (!profile) {
    return <div className="section muted">Loading skill memory…</div>;
  }

  return (
    <div className="section">
      <div className="topbar">
        <div>
          <h2 style={{ margin: 0 }}>Skill profile</h2>
          <p className="muted" style={{ margin: "0.3rem 0 0" }}>
            Local memory of what you demonstrated — not a leaderboard.
          </p>
        </div>
        <Link className="btn teal" to="/setup">
          New practice
        </Link>
      </div>

      {profile.focus.length > 0 && (
        <p className="pill">Current focus: {profile.focus.join(" · ")}</p>
      )}

      <div className="grid-2" style={{ marginTop: "1rem" }}>
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Competencies</h3>
          {profile.skills.length === 0 ? (
            <p className="muted">Complete a mock to seed your skill graph.</p>
          ) : (
            profile.skills
              .slice()
              .sort((a, b) => a.mastery - b.mastery)
              .map((skill) => (
                <div key={skill.competency} style={{ marginBottom: "0.85rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem" }}>
                    <strong>{skill.competency}</strong>
                    <span className="muted">{Math.round(skill.mastery * 100)}%</span>
                  </div>
                  <div
                    style={{
                      height: 8,
                      borderRadius: 999,
                      background: "#d5dee8",
                      overflow: "hidden",
                      marginTop: 6,
                    }}
                  >
                    <div
                      style={{
                        width: `${Math.round(skill.mastery * 100)}%`,
                        height: "100%",
                        background: "var(--teal)",
                      }}
                    />
                  </div>
                  {skill.failure_patterns[0] && (
                    <p className="muted" style={{ margin: "0.35rem 0 0", fontSize: "0.9rem" }}>
                      Pattern: {skill.failure_patterns[0]}
                    </p>
                  )}
                </div>
              ))
          )}
        </div>

        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Pending drills</h3>
          {profile.pending_drills.length === 0 ? (
            <p className="muted">No open drills. Finish a session report to get prescriptions.</p>
          ) : (
            profile.pending_drills.map((drill) => (
              <div key={drill.id} style={{ marginBottom: "1rem" }}>
                <strong>{drill.competency}</strong>
                <p style={{ margin: "0.35rem 0" }}>{drill.prompt}</p>
                <p className="muted" style={{ marginTop: 0 }}>{drill.why}</p>
                <button
                  className="btn secondary"
                  type="button"
                  disabled={busy === drill.id}
                  onClick={() => markDone(drill.id)}
                >
                  {busy === drill.id ? "Saving…" : "Mark practiced"}
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="panel" style={{ marginTop: "1rem" }}>
        <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Practice history</h3>
        {history.length === 0 ? (
          <p className="muted">No sessions yet.</p>
        ) : (
          <ul className="list-clean">
            {history.map((s) => {
              const finished = s.status === "scored" || s.status === "complete";
              return (
                <li key={s.id} style={{ marginBottom: "0.5rem" }}>
                  <Link to={finished ? `/report/${s.id}` : `/room/${s.id}`}>
                    {new Date(s.created_at * 1000).toLocaleDateString()} · {s.role} · {s.pack_id} · {s.mode}
                  </Link>{" "}
                  <span className="muted">
                    {s.overall != null ? `score ${s.overall}` : finished ? "ready to score" : "in progress"}
                  </span>
                </li>
              );
            })}
          </ul>
        )}
        <p className="muted" style={{ marginBottom: 0 }}>
          Compare the same pack over time, not one score in isolation.
        </p>
      </div>

      {error && <p className="error">{error}</p>}
    </div>
  );
}
