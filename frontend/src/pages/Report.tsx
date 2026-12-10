import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import type { Report as ReportType, Session } from "../api";

function humanizeDim(name: string): string {
  return name.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export function ReportPage() {
  const { sessionId = "" } = useParams();
  const navigate = useNavigate();
  const [report, setReport] = useState<ReportType | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) return;
    Promise.all([api.getSession(sessionId), api.report(sessionId)])
      .then(([sessionData, reportData]) => {
        setSession(sessionData);
        setReport(reportData);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load report"));
  }, [sessionId]);

  if (error) {
    return (
      <div className="section">
        <p className="error">{error}</p>
        <Link to="/setup">Start another loop</Link>
      </div>
    );
  }

  if (!report || !session) {
    return <div className="section muted">Scoring with evidence…</div>;
  }

  return (
    <div className="section">
      <div className="topbar">
        <div>
          <h2 style={{ margin: 0 }}>Debrief</h2>
          <p className="muted" style={{ margin: "0.3rem 0 0" }}>
            {session.role} · {session.pack_id} · {session.mode} · {session.turns.length} turns
          </p>
        </div>
        <div className="cta-row">
          <button className="btn teal" type="button" onClick={() => navigate("/setup")}>
            Practice again
          </button>
          <Link className="btn secondary" to="/dashboard">
            Skill profile
          </Link>
        </div>
      </div>

      {report.scoring === "signals" && (
        <p className="panel muted" style={{ marginBottom: "1rem" }}>
          <strong>Offline signal check, not a grade.</strong> No evaluator model was used, so these numbers only
          reflect observable signals (a result, reasoning, an example, ownership, length, hedging), not whether your
          answers were correct. Pick an LLM provider in Setup for a real assessment.
        </p>
      )}

      <div className="grid-2">
        <div className="panel" style={{ display: "flex", gap: "1.25rem", alignItems: "center" }}>
          <div className="score-ring" style={{ ["--score" as string]: report.overall }}>
            <span>{report.overall}</span>
          </div>
          <div>
            <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Overall</h3>
            <p className="muted" style={{ margin: 0 }}>{report.summary}</p>
          </div>
        </div>
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Dimensions</h3>
          <ul className="list-clean">
            {report.dimensions.map((dim) => (
              <li key={dim.name}>
                <strong>{humanizeDim(dim.name)}: {dim.score}</strong> — {dim.note}
              </li>
            ))}
          </ul>
        </div>
      </div>

      {report.drills.length > 0 && (
        <div className="panel" style={{ marginTop: "1rem" }}>
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Do these 3 drills</h3>
          <p className="muted">Improvement loop: diagnose → prescribe → re-practice. Mark complete on the dashboard.</p>
          <ol className="list-clean">
            {report.drills.map((drill) => (
              <li key={drill.id} style={{ marginBottom: "0.75rem" }}>
                <strong>{drill.competency}</strong>
                <div>{drill.prompt}</div>
                <span className="muted">{drill.why}</span>
              </li>
            ))}
          </ol>
          <Link className="btn teal" to="/dashboard">Open drills</Link>
        </div>
      )}

      <div className="grid-3" style={{ marginTop: "1rem" }}>
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Strengths</h3>
          <ul className="list-clean">{report.strengths.map((item) => <li key={item}>{item}</li>)}</ul>
        </div>
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Gaps</h3>
          <ul className="list-clean">{report.gaps.map((item) => <li key={item}>{item}</li>)}</ul>
        </div>
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Next steps</h3>
          <ul className="list-clean">{report.next_steps.map((item) => <li key={item}>{item}</li>)}</ul>
        </div>
      </div>

      <div className="panel" style={{ marginTop: "1rem" }}>
        <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Evidence by turn</h3>
        {report.turn_evidence.map((ev) => (
          <div key={ev.question_id} style={{ marginBottom: "1.25rem", paddingBottom: "1rem", borderBottom: "1px solid var(--line)" }}>
            <strong>{ev.question}</strong>
            <p className="muted" style={{ margin: "0.25rem 0" }}>
              {ev.competency} · substance {ev.technical_score} · delivery {ev.communication_score}
              {ev.words ? ` · ${ev.words} words` : ""}
              {ev.seconds ? ` · ${Math.round(ev.seconds)}s` : ""}
            </p>
            {ev.items.map((item, idx) => (
              <div key={`${ev.question_id}-${idx}`}>
                <p style={{ fontStyle: "italic" }}>&ldquo;{item.quote}&rdquo;</p>
                <p><strong>Demonstrated:</strong> {item.demonstrated.join(" ")}</p>
                {item.missing.length > 0 && <p><strong>Missing:</strong> {item.missing.join(" ")}</p>}
                <p className="muted"><strong>Drill:</strong> {item.recommended_drill.prompt}</p>
              </div>
            ))}
          </div>
        ))}
      </div>

      <div className="panel" style={{ marginTop: "1rem" }}>
        <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Transcript</h3>
        {session.turns.map((turn) => {
          const exchanges =
            turn.exchanges && turn.exchanges.length
              ? turn.exchanges
              : [{ prompt: turn.question, answer: turn.answer, seconds: turn.seconds ?? 0, is_follow_up: false }];
          return (
            <div key={turn.question_id} style={{ marginBottom: "1rem" }}>
              {exchanges.map((ex, idx) => (
                <div key={`${turn.question_id}-${idx}`} className={`transcript-exchange${ex.is_follow_up ? " follow" : ""}`}>
                  <p style={{ margin: "0 0 0.25rem", whiteSpace: "pre-wrap" }}>
                    <strong>{ex.is_follow_up ? "Follow-up" : "Q"}:</strong> {ex.prompt}
                  </p>
                  <p style={{ margin: 0, whiteSpace: "pre-wrap" }}>
                    A: {ex.answer}
                    {ex.seconds ? <span className="muted"> ({Math.round(ex.seconds)}s)</span> : null}
                  </p>
                </div>
              ))}
            </div>
          );
        })}
      </div>
    </div>
  );
}
