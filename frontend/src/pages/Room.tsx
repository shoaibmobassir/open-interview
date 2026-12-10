import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import type { Question, Session } from "../api";

export function Room() {
  const { sessionId = "" } = useParams();
  const navigate = useNavigate();
  const [session, setSession] = useState<Session | null>(null);
  const [question, setQuestion] = useState<Question | null>(null);
  const [followUp, setFollowUp] = useState<string | null>(null);
  const [intent, setIntent] = useState("advance");
  const [transcript, setTranscript] = useState("");
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mediaRecorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);

  const progress = useMemo(() => {
    if (!session) return "—";
    return `${Math.min(session.current_index + 1, session.questions.length)} / ${session.questions.length}`;
  }, [session]);

  const sttIsMock = session?.stt_provider === "mock";

  useEffect(() => {
    if (!sessionId) return;
    api
      .getSession(sessionId)
      .then((data) => {
        setSession(data);
        setIntent(data.last_intent || "advance");
        const done =
          data.status === "complete" || data.current_index >= data.questions.length;
        if (done) {
          navigate(`/report/${sessionId}`, { replace: true });
          return;
        }
        setQuestion(data.questions[data.current_index] ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load session"));
  }, [sessionId, navigate]);

  useEffect(() => {
    if (!sessionId || !question) return;
    if (session?.tts_provider === "mock") return; // no fake beep as "speech"
    const text = followUp ?? question.prompt;
    let cancelled = false;
    (async () => {
      try {
        const blob = await api.speak(sessionId, text);
        if (cancelled) return;
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        await audio.play();
        audio.onended = () => URL.revokeObjectURL(url);
      } catch {
        /* ignore autoplay / provider issues */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [sessionId, question?.id, followUp, session?.tts_provider]);

  async function startRecording() {
    setError(null);
    if (sttIsMock) {
      setError("STT is mock — type your answer in the box. No pre-filled text is inserted.");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Microphone capture is not available in this browser. Type your answer instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunks.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.current.push(event.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        const blob = new Blob(chunks.current, { type: "audio/webm" });
        setBusy(true);
        try {
          const result = await api.transcribe(sessionId, blob);
          if (!result.text.trim()) {
            setError("Transcription returned empty text. Type your answer instead.");
            setTranscript("");
          } else {
            setTranscript(result.text);
          }
        } catch (err) {
          setError(err instanceof Error ? err.message : "Transcription failed");
        } finally {
          setBusy(false);
        }
      };
      mediaRecorder.current = recorder;
      recorder.start();
      setRecording(true);
    } catch (err) {
      setError(
        err instanceof Error
          ? `Microphone blocked: ${err.message}. Type your answer instead.`
          : "Microphone permission denied. Type your answer instead.",
      );
    }
  }

  function stopRecording() {
    mediaRecorder.current?.stop();
    setRecording(false);
  }

  async function submit() {
    if (!transcript.trim()) {
      setError("Type an answer first.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const result = await api.answer(sessionId, transcript.trim(), true);
      setSession(result.session);
      setIntent(result.intent);
      if (result.follow_up) {
        setFollowUp(result.follow_up);
        setTranscript("");
        return;
      }
      setFollowUp(null);
      setTranscript("");
      if (result.done) {
        navigate(`/report/${sessionId}`);
        return;
      }
      setQuestion(result.next_question);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit answer");
    } finally {
      setBusy(false);
    }
  }

  if (error && !session) {
    return (
      <div className="section">
        <p className="error">{error}</p>
        <Link className="btn secondary" to="/setup">Back to setup</Link>
      </div>
    );
  }

  if (!session || !question) {
    return (
      <div className="section">
        <p className="muted">{error ?? "Loading room…"}</p>
        <div className="cta-row">
          <Link className="btn secondary" to="/setup">Back to setup</Link>
          {sessionId ? (
            <Link className="btn teal" to={`/report/${sessionId}`}>Open report</Link>
          ) : null}
        </div>
      </div>
    );
  }

  return (
    <div className="section">
      <div className="topbar" style={{ marginBottom: "1rem" }}>
        <div>
          <h2 style={{ margin: 0 }}>{session.role}</h2>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            {session.pack_id} · {session.mode} · {session.level} · LLM {session.llm_provider} · STT{" "}
            {session.stt_provider} · TTS {session.tts_provider}
            {session.rounds?.length ? ` · rounds: ${session.rounds.join(", ")}` : ""}
          </p>
          {session.analysis && (
            <p className="muted" style={{ margin: "0.35rem 0 0", maxWidth: "52rem" }}>
              Orchestrator: {session.analysis}
            </p>
          )}
        </div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
          <span className="pill">Intent: {followUp ? intent : "listening"}</span>
          {question.round && <span className="pill">Round: {question.round}</span>}
          <span className="pill">Question {progress}</span>
        </div>
      </div>

      <div className="room">
        <div className="panel question-card">
          <div>
            <div className="kind">
              {followUp ? `Follow-up · ${intent}` : `${question.kind} · ${question.competency}`}
            </div>
            <h2>{followUp ?? question.prompt}</h2>
            {session.mode === "learn" && !followUp && (
              <p style={{ opacity: 0.8, margin: 0 }}>
                Frame: Clarify → Approach → Evidence → Trade-off.
              </p>
            )}
          </div>
          <div className="meter">
            <span className={`rec-dot ${recording ? "live" : ""}`} />
            <span>{recording ? "Listening…" : busy ? "Working…" : "Your turn"}</span>
          </div>
        </div>

        <div className="panel" style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
          <div className="cta-row">
            {sttIsMock ? (
              <p className="muted" style={{ margin: 0 }}>
                Type your answer below. Recording is disabled while STT is mock (no fake transcript).
              </p>
            ) : !recording ? (
              <button className="btn teal" type="button" onClick={startRecording} disabled={busy}>
                Record answer
              </button>
            ) : (
              <button className="btn danger" type="button" onClick={stopRecording}>
                Stop &amp; transcribe
              </button>
            )}
          </div>

          <label className="field">
            Your answer
            <textarea
              className="transcript-box"
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Type your answer here."
            />
          </label>

          {error && <p className="error">{error}</p>}

          <button className="btn" type="button" onClick={submit} disabled={busy || !transcript.trim()}>
            Submit answer
          </button>
        </div>
      </div>
    </div>
  );
}
