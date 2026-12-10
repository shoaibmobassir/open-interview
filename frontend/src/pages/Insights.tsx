import { useMemo, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { FALLBACK_ROLES, LLM_MODELS, api } from "../api";
import type { Credentials, JdInsights, Level, LlmProvider } from "../api";
import { Dashboard } from "./Dashboard";

type Tab = "jd" | "skills";

const LEVELS: Level[] = ["intern", "junior", "mid", "senior", "staff"];
const LLMS: LlmProvider[] = ["mock", "deepseek", "openrouter", "groq", "openai", "ollama"];

const SAMPLE_JD = `About Acme AI
We are a Series B AI product company building GenAI tools for developers.

Role: AI Engineer (mid)
Responsibilities:
- Design and ship RAG pipelines with evaluation harnesses
- Own latency, safety, and retrieval quality in production
- Partner with product on agent workflows and trade-offs

Requirements:
- Strong Python and TypeScript
- Experience with LLMs, embeddings, vector search
- Comfortable with system design for AI features
- Collaborative, ownership-oriented culture

Nice to have:
- Prior work on Kubernetes or AWS
- Published eval frameworks or open-source contributions`;

export function Insights() {
  const [params, setParams] = useSearchParams();
  const tab: Tab = params.get("tab") === "skills" ? "skills" : "jd";
  const navigate = useNavigate();

  const [jd, setJd] = useState("");
  const [roleHint, setRoleHint] = useState("");
  const [level, setLevel] = useState<Level>("mid");
  const [llm, setLlm] = useState<LlmProvider>("mock");
  const [llmModel, setLlmModel] = useState("mock");
  const [creds, setCreds] = useState<Credentials>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<JdInsights | null>(null);

  const modelOptions = useMemo(() => LLM_MODELS[llm] ?? [], [llm]);

  function setTab(next: Tab) {
    setParams(next === "skills" ? { tab: "skills" } : {});
  }

  function setCred<K extends keyof Credentials>(key: K, value: string) {
    setCreds((prev) => ({ ...prev, [key]: value }));
  }

  async function onAnalyze(event: FormEvent) {
    event.preventDefault();
    if (jd.trim().length < 40) {
      setError("Paste a fuller job description — a few sentences of requirements help.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const insights = await api.analyzeJd({
        job_description: jd,
        role_hint: roleHint,
        level,
        llm_provider: llm,
        llm_model: llm === "mock" ? "" : llmModel,
        credentials: {
          ...creds,
          llm_model: llm === "mock" ? "" : llmModel,
        },
      });
      setResult(insights);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not analyze JD");
    } finally {
      setBusy(false);
    }
  }

  function practiceWithPack(packId: string, roleLabel: string) {
    const qs = new URLSearchParams({
      pack: packId,
      role: result?.detected_role.id ?? "other",
      jd: "1",
    });
    try {
      sessionStorage.setItem("oi_prep_jd", jd);
      sessionStorage.setItem("oi_prep_role_label", roleLabel);
      sessionStorage.setItem("oi_prep_pack", packId);
      if (result?.detected_role.id) sessionStorage.setItem("oi_prep_role_id", result.detected_role.id);
    } catch {
      /* ignore quota */
    }
    navigate(`/setup?${qs.toString()}`);
  }

  return (
    <div className="section insights-page">
      <div className="insights-hero">
        <div>
          <p className="eyebrow">Prep · Insights</p>
          <h2>Company JD → interview roadmap</h2>
          <p className="lede">
            Paste any company job description. Get topics to cover, question types to expect,
            a day-by-day plan, and a company-shaped interview loop — then jump into practice.
          </p>
        </div>
      </div>

      <div className="tab-row" role="tablist" aria-label="Prep tabs">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "jd"}
          className={`tab-btn${tab === "jd" ? " active" : ""}`}
          onClick={() => setTab("jd")}
        >
          Paste JD → roadmap
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "skills"}
          className={`tab-btn${tab === "skills" ? " active" : ""}`}
          onClick={() => setTab("skills")}
        >
          Skill memory
        </button>
      </div>

      {tab === "skills" ? (
        <Dashboard />
      ) : (
        <div className="insights-grid">
          <form className="panel setup-panel jd-form" onSubmit={onAnalyze}>
            <h3>Paste company JD</h3>
            <label className="field">
              Job description
              <textarea
                value={jd}
                onChange={(e) => setJd(e.target.value)}
                placeholder="Paste the full JD: company blurb, responsibilities, requirements, stack, culture…"
                rows={12}
                required
              />
            </label>
            <button
              type="button"
              className="btn secondary"
              style={{ alignSelf: "flex-start" }}
              onClick={() => {
                setJd(SAMPLE_JD);
                setRoleHint("AI Engineer");
                setError(null);
              }}
            >
              Use sample AI Engineer JD
            </button>

            <div className="grid-2">
              <label className="field">
                Role hint (optional)
                <input
                  list="role-hints"
                  value={roleHint}
                  onChange={(e) => setRoleHint(e.target.value)}
                  placeholder="e.g. AI Engineer"
                />
                <datalist id="role-hints">
                  {FALLBACK_ROLES.filter((r) => r.id !== "other").map((r) => (
                    <option key={r.id} value={r.label} />
                  ))}
                </datalist>
              </label>
              <label className="field">
                Level
                <select value={level} onChange={(e) => setLevel(e.target.value as Level)}>
                  {LEVELS.map((item) => (
                    <option key={item} value={item}>{item}</option>
                  ))}
                </select>
              </label>
            </div>

            <div className="grid-2">
              <label className="field">
                Analyzer LLM
                <select
                  value={llm}
                  onChange={(e) => {
                    const next = e.target.value as LlmProvider;
                    setLlm(next);
                    setLlmModel((LLM_MODELS[next] ?? [])[0]?.id ?? "mock");
                  }}
                >
                  {LLMS.map((provider) => (
                    <option key={provider} value={provider}>
                      {provider === "mock" ? "mock (offline heuristic)" : provider}
                    </option>
                  ))}
                </select>
              </label>
              {llm !== "mock" && (
                <label className="field">
                  Model
                  <select value={llmModel} onChange={(e) => setLlmModel(e.target.value)}>
                    {modelOptions.map((model) => (
                      <option key={model.id} value={model.id}>{model.label}</option>
                    ))}
                  </select>
                </label>
              )}
            </div>

            {llm === "deepseek" && (
              <label className="field">
                DeepSeek API key
                <input type="password" value={creds.deepseek_api_key ?? ""} onChange={(e) => setCred("deepseek_api_key", e.target.value)} />
              </label>
            )}
            {llm === "openrouter" && (
              <label className="field">
                OpenRouter API key
                <input type="password" value={creds.openrouter_api_key ?? ""} onChange={(e) => setCred("openrouter_api_key", e.target.value)} />
              </label>
            )}
            {llm === "groq" && (
              <label className="field">
                Groq API key
                <input type="password" value={creds.groq_api_key ?? ""} onChange={(e) => setCred("groq_api_key", e.target.value)} />
              </label>
            )}
            {llm === "openai" && (
              <label className="field">
                OpenAI API key
                <input type="password" value={creds.openai_api_key ?? ""} onChange={(e) => setCred("openai_api_key", e.target.value)} />
              </label>
            )}
            {llm === "ollama" && (
              <label className="field">
                Ollama base URL
                <input value={creds.ollama_base_url ?? "http://127.0.0.1:11434"} onChange={(e) => setCred("ollama_base_url", e.target.value)} />
              </label>
            )}

            {error && <p className="error">{error}</p>}

            <div className="cta-row" style={{ marginTop: "0.5rem" }}>
              <button className="btn teal" type="submit" disabled={busy}>
                {busy ? "Analyzing…" : "Build prep roadmap"}
              </button>
              <Link className="btn secondary" to="/setup">Skip to practice</Link>
            </div>
            <p className="muted" style={{ marginBottom: 0, fontSize: "0.88rem" }}>
              Mock mode works offline. Add a key to refine topics and sample questions for this company.
            </p>
          </form>

          <div className="insights-result">
            {!result ? (
              <div className="panel empty-insights">
                <h3>What you get</h3>
                <ul className="list-clean">
                  <li>Company profile (domain, stage, culture)</li>
                  <li>Must-have vs nice-to-have skills</li>
                  <li>Likely interview rounds for this role</li>
                  <li>Topics + question types to expect</li>
                  <li>Day-by-day roadmap + checklist</li>
                  <li>What else panels often ask</li>
                </ul>
                <p className="muted">Paste a JD on the left — or try the sample.</p>
              </div>
            ) : (
              <>
                <article className="panel result-summary">
                  <div className="result-meta">
                    <span className="pill">{result.source}</span>
                    <span className="pill">
                      {result.detected_role.label} · {Math.round(result.detected_role.confidence * 100)}% match
                    </span>
                  </div>
                  <h3 style={{ marginTop: "0.75rem" }}>{result.summary}</h3>
                  <div className="company-chips">
                    {result.company_profile.name && (
                      <span><strong>Company</strong> {result.company_profile.name}</span>
                    )}
                    <span><strong>Domain</strong> {result.company_profile.domain}</span>
                    <span><strong>Stage</strong> {result.company_profile.stage}</span>
                  </div>
                  <ul className="list-clean">
                    {result.company_profile.culture_signals.map((signal) => (
                      <li key={signal}>{signal}</li>
                    ))}
                  </ul>
                  <div className="cta-row">
                    <button
                      type="button"
                      className="btn teal"
                      onClick={() => practiceWithPack(result.suggested_pack.id, result.detected_role.label)}
                    >
                      Practice with {result.suggested_pack.name}
                    </button>
                  </div>
                </article>

                {(result.company_profile.must_haves?.length || result.company_profile.nice_to_haves?.length) ? (
                  <section className="panel">
                    <h3>Skills from this JD</h3>
                    {!!result.company_profile.must_haves?.length && (
                      <div className="skill-block">
                        <p className="eyebrow">Must-have</p>
                        <div className="chip-row">
                          {result.company_profile.must_haves.map((skill) => (
                            <span key={skill} className="skill-chip must">{skill}</span>
                          ))}
                        </div>
                      </div>
                    )}
                    {!!result.company_profile.nice_to_haves?.length && (
                      <div className="skill-block">
                        <p className="eyebrow">Nice-to-have</p>
                        <div className="chip-row">
                          {result.company_profile.nice_to_haves.map((skill) => (
                            <span key={skill} className="skill-chip nice">{skill}</span>
                          ))}
                        </div>
                      </div>
                    )}
                  </section>
                ) : null}

                {!!result.interview_format?.length && (
                  <section className="panel">
                    <h3>Likely interview loop</h3>
                    <div className="format-list">
                      {result.interview_format.map((round) => (
                        <div key={round.round} className="format-row">
                          <strong>{round.round}</strong>
                          <p className="muted" style={{ margin: "0.2rem 0" }}>{round.focus}</p>
                          {round.tip && <p className="tip">{round.tip}</p>}
                        </div>
                      ))}
                    </div>
                  </section>
                )}

                <section className="panel">
                  <h3>Topics to cover</h3>
                  <div className="topic-list">
                    {result.topics.map((topic) => (
                      <div key={topic.name} className="topic-row">
                        <div>
                          <strong>{topic.name}</strong>
                          <p className="muted" style={{ margin: "0.25rem 0 0" }}>{topic.why}</p>
                        </div>
                        <span className={`priority priority-${topic.priority}`}>{topic.priority}</span>
                      </div>
                    ))}
                  </div>
                </section>

                <section className="panel">
                  <h3>Question types to expect</h3>
                  {result.question_types.map((qt) => (
                    <div key={qt.type} className="qt-block">
                      <div className="qt-head">
                        <strong>{qt.type}</strong>
                        <span className="pill">{qt.likelihood}</span>
                      </div>
                      {qt.how_to_prep && <p className="muted">{qt.how_to_prep}</p>}
                      <ul className="list-clean">
                        {qt.examples.map((ex) => (
                          <li key={ex}>{ex}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </section>

                <section className="panel">
                  <h3>Prep roadmap</h3>
                  <div className="roadmap">
                    {result.roadmap.map((phase) => (
                      <div key={phase.day_range} className="roadmap-phase">
                        <p className="eyebrow">{phase.day_range}</p>
                        <h4>{phase.focus}</h4>
                        <ul className="list-clean">
                          {phase.actions.map((action) => (
                            <li key={action}>{action}</li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                </section>

                {!!result.checklist?.length && (
                  <section className="panel">
                    <h3>Checklist</h3>
                    <ul className="checklist">
                      {result.checklist.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </section>
                )}

                <section className="panel">
                  <h3>What else can be asked</h3>
                  <ul className="list-clean">
                    {result.also_ask.map((q) => (
                      <li key={q}>{q}</li>
                    ))}
                  </ul>
                </section>

                {result.suggested_packs.length > 0 && (
                  <section className="panel">
                    <h3>Suggested packs</h3>
                    <div className="pack-suggest">
                      {result.suggested_packs.map((pack) => (
                        <button
                          key={pack.id}
                          type="button"
                          className="pack-chip"
                          onClick={() => practiceWithPack(pack.id, result.detected_role.label)}
                        >
                          <strong>{pack.name}</strong>
                          <span className="muted">{pack.why}</span>
                        </button>
                      ))}
                    </div>
                  </section>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
