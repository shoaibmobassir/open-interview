import { Link } from "react-router-dom";

export function Home() {
  return (
    <div>
      <section className="hero">
        <div>
          <h1>The open-source gym for job interviews.</h1>
          <p className="lead">
            Not another five-question chatbot with a vanity score. Practice resume defence, handle
            adaptive follow-ups, and get evidence-grounded drills so you improve — especially if you
            do not have mentors or paid coaches.
          </p>
          <div className="cta-row">
            <Link className="btn teal" to="/setup">
              Start a practice loop
            </Link>
            <Link className="btn secondary" to="/insights">
              Prep from company JD
            </Link>
            <Link className="btn secondary" to="/dashboard">
              Skill profile
            </Link>
          </div>
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div>
            <div className="kind">Improvement loop</div>
            <p style={{ fontFamily: "var(--font-display)", fontSize: "1.45rem", margin: "0.6rem 0 0", maxWidth: "18ch" }}>
              Diagnose → prescribe drills → re-test on unseen prompts.
            </p>
          </div>
          <div className="wave">
            <span /><span /><span /><span /><span /><span />
          </div>
        </div>
      </section>

      <section className="section grid-3">
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Speak what you know</h3>
          <p className="muted">Students often solve offline then freeze. Train think-aloud: Clarify → Approach → Evidence → Trade-off.</p>
        </div>
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>Defend the resume</h3>
          <p className="muted">Every metric and project claim becomes a question tree — ownership, failure, scale, baselines.</p>
        </div>
        <div className="panel">
          <h3 style={{ marginTop: 0, fontFamily: "var(--font-display)" }}>BYOK, not another bill</h3>
          <p className="muted">DeepSeek, OpenRouter, Groq, OpenAI, Ollama for brains. Cartesia, Deepgram, ElevenLabs for voice. Or mock for free.</p>
        </div>
      </section>
    </div>
  );
}
