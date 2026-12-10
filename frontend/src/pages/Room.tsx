import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import type { Question, Session } from "../api";

const FOLLOW_UP_BUDGET_SECONDS = 90;

function formatClock(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** Render a prompt, turning ```lang fenced blocks into code. */
function PromptText({ text }: { text: string }) {
  const parts = text.split(/```[a-zA-Z0-9]*\n?/);
  if (parts.length === 1) return <h2>{text}</h2>;
  return (
    <div className="prompt-rich">
      {parts.map((part, i) =>
        i % 2 === 1 ? (
          <pre key={i} className="code-block">
            <code>{part.replace(/\n$/, "")}</code>
          </pre>
        ) : part.trim() ? (
          <h2 key={i}>{part.trim()}</h2>
        ) : null,
      )}
    </div>
  );
}

/** Pick a recording format the browser supports (Safari has no webm). */
function recorderOptions(): MediaRecorderOptions | undefined {
  if (typeof MediaRecorder === "undefined" || !MediaRecorder.isTypeSupported) return undefined;
  for (const mimeType of ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"]) {
    if (MediaRecorder.isTypeSupported(mimeType)) return { mimeType };
  }
  return undefined;
}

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
  const [promptStartedAt, setPromptStartedAt] = useState(() => Date.now());
  const [now, setNow] = useState(() => Date.now());
  const mediaRecorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const progress = useMemo(() => {
    if (!session) return "—";
    return `${Math.min(session.current_index + 1, session.questions.length)} / ${session.questions.length}`;
  }, [session]);

  const sttIsMock = session?.stt_provider === "mock";
  const ttsProvider = session?.tts_provider;
  const promptText = followUp ?? question?.prompt ?? "";
  const budget = followUp ? FOLLOW_UP_BUDGET_SECONDS : question?.time_limit_seconds || 0;
  const elapsed = (now - promptStartedAt) / 1000;
  const overBudget = budget > 0 && elapsed > budget;

  function showPrompt(nextQuestion: Question | null, nextFollowUp: string | null) {
    setQuestion(nextQuestion);
    setFollowUp(nextFollowUp);
    setTranscript("");
    setPromptStartedAt(Date.now());
    setNow(Date.now());
  }

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!sessionId) return;
    api
      .getSession(sessionId)
      .then((data) => {
        setSession(data);
        setIntent(data.last_intent || "advance");
        const done = data.status === "complete" || data.status === "scored" || data.current_index >= data.questions.length;
        if (done) {
          navigate(`/report/${sessionId}`, { replace: true });
          return;
        }
        // Resume mid follow-up after a reload.
        const current = data.questions[data.current_index] ?? null;
        const turn = current ? data.turns.find((t) => t.question_id === current.id) : undefined;
        const pendingFollowUp =
          data.active_followup_count > 0 && turn?.follow_ups.length ? turn.follow_ups[turn.follow_ups.length - 1] : null;
        showPrompt(current, pendingFollowUp);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load session"));
  }, [sessionId, navigate]);

  // Speak each new prompt with the session's TTS; stop the previous one first.
  useEffect(() => {
    if (!sessionId || !promptText || !ttsProvider || ttsProvider === "mock") return;
    let cancelled = false;
    let url: string | null = null;
    (async () => {
      try {
        const blob = await api.speak(sessionId, promptText.replace(/```[\s\S]*?```/g, " (code shown on screen) "));
        if (cancelled) return;
        url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        audioRef.current = audio;
        await audio.play();
      } catch {
        /* autoplay blocked or provider error — the prompt is still on screen */
      }
    })();
    return () => {
      cancelled = true;
      audioRef.current?.pause();
      audioRef.current = null;
      if (url) URL.revokeObjectURL(url);
    };
  }, [sessionId, promptText, ttsProvider]);

  async function startRecording() {
    setError(null);
    if (sttIsMock) {
      setError("STT is mock — type your answer in the box. No pre-filled text is inserted.");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("Microphone capture is not available in this browser. Type your answer instead.");
      return;
    }
    try {
      audioRef.current?.pause();
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream, recorderOptions());
      chunks.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.current.push(event.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        const blob = new Blob(chunks.current, { type: recorder.mimeType || "audio/webm" });
        setBusy(true);
        try {
          const result = await api.transcribe(sessionId, blob);
          if (!result.text.trim()) {
            setError("Transcription returned empty text. Type your answer instead.");
          } else {
            setTranscript((prev) => (prev.trim() ? `${prev.trim()} ${result.text}` : result.text));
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
      const seconds = Math.round((Date.now() - promptStartedAt) / 1000);
      const result = await api.answer(sessionId, transcript.trim(), true, seconds);
      setSession(result.session);
      setIntent(result.intent);
      if (result.follow_up) {
        showPrompt(question, result.follow_up);
        return;
      }
      if (result.done) {
        navigate(`/report/${sessionId}`);
        return;
      }
      showPrompt(result.next_question, null);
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

  const peopleQuestion = ["behavioral", "resume_defence", "hr", "warmup", "screen"].includes(question.kind);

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
              Plan: {session.analysis}
            </p>
          )}
        </div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
          {followUp && <span className="pill">Follow-up: {intent}</span>}
          {question.round && <span className="pill">Round: {question.round}</span>}
          <span className="pill">Question {progress}</span>
        </div>
      </div>

      <div className="room">
        <div className="panel question-card">
          <div>
            <div className="kind">
              {followUp ? `Follow-up · ${intent}` : `${question.kind.replace("_", " ")} · ${question.competency}`}
            </div>
            <PromptText text={promptText} />
            {session.mode === "learn" && !followUp && (
              <p style={{ opacity: 0.8, margin: 0 }}>
                {peopleQuestion
                  ? "Frame: Situation → what you did (say “I”) → result with a number → what you learned."
                  : "Frame: Clarify → Approach → Evidence → Trade-off."}
              </p>
            )}
          </div>
          <div className="meter">
            <span className={`rec-dot ${recording ? "live" : ""}`} />
            <span>{recording ? "Listening…" : busy ? "Working…" : "Your turn"}</span>
            <span
              className={`timer${overBudget ? " over" : ""}`}
              title="Soft time budget for this answer. Real interviews, and AI screens especially, cut long answers short."
            >
              {formatClock(elapsed)}
              {budget ? ` / ${formatClock(budget)}` : ""}
            </span>
          </div>
        </div>

        <div className="panel" style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
          <div className="cta-row">
            {sttIsMock ? (
              <p className="muted" style={{ margin: 0 }}>
                Type your answer below, or say it out loud first and then type it. Recording needs a speech-to-text
                provider (set one up in Setup).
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

          {overBudget && (
            <p className="muted" style={{ margin: 0 }}>
              Over the time budget. Wrap up with your headline and result. Long answers get cut off in real screens.
            </p>
          )}
          {error && <p className="error">{error}</p>}

          <button className="btn" type="button" onClick={submit} disabled={busy || recording || !transcript.trim()}>
            Submit answer
          </button>
        </div>
      </div>
    </div>
  );
}
