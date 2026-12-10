import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { FALLBACK_PACKS, FALLBACK_ROLES, FALLBACK_ROLE_TO_PACK, LLM_MODELS, api } from "../api";
import type {
  Credentials,
  Level,
  LlmProvider,
  ModelOption,
  Pack,
  PracticeMode,
  Provider,
  ProviderStatus,
  ResumeParser,
  RolePreset,
  Track,
} from "../api";

type Step = 1 | 2 | 3;

const LEVELS: Level[] = ["intern", "junior", "mid", "senior", "staff"];
const VOICE: Provider[] = ["mock", "deepgram", "cartesia", "elevenlabs"];
const LLMS: LlmProvider[] = ["mock", "deepseek", "openrouter", "groq", "openai", "ollama"];
const MODES: PracticeMode[] = ["learn", "drill", "mock"];
const PARSERS: ResumeParser[] = ["basic", "docling", "nvidia"];

function trackForPack(packId: string): Track {
  if (packId === "resume-defence") return "resume_defence";
  if (packId.includes("behavioral") || packId.includes("hr") || packId === "campus-hr") return "behavioral";
  if (packId.includes("technical") || packId.includes("system") || packId.includes("backend")) return "technical";
  return "mixed";
}

function invertMap(roleToPack: Record<string, string>): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [role, pack] of Object.entries(roleToPack)) {
    if (!out[pack]) out[pack] = role;
  }
  return out;
}

function keyForLlm(llm: LlmProvider, creds: Credentials): string {
  switch (llm) {
    case "deepseek":
      return creds.deepseek_api_key ?? "";
    case "openrouter":
      return creds.openrouter_api_key ?? "";
    case "groq":
      return creds.groq_api_key ?? "";
    case "openai":
      return creds.openai_api_key ?? "";
    case "ollama":
      return creds.ollama_base_url ?? "http://127.0.0.1:11434";
    case "mock":
      return "mock";
    default: {
      const _exhaustive: never = llm;
      return _exhaustive;
    }
  }
}

function keyForVoice(provider: Provider, creds: Credentials): string {
  switch (provider) {
    case "deepgram":
      return creds.deepgram_api_key ?? "";
    case "cartesia":
      return creds.cartesia_api_key ?? "";
    case "elevenlabs":
      return creds.elevenlabs_api_key ?? "";
    case "mock":
      return "mock";
    default: {
      const _exhaustive: never = provider;
      return _exhaustive;
    }
  }
}

export function Setup() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [step, setStep] = useState<Step>(1);

  const [providers, setProviders] = useState<ProviderStatus | null>(null);
  const [packs, setPacks] = useState<Pack[]>([]);
  const [roles, setRoles] = useState<RolePreset[]>([]);
  const [roleToPack, setRoleToPack] = useState<Record<string, string>>(FALLBACK_ROLE_TO_PACK);
  const [packToRole, setPackToRole] = useState<Record<string, string>>(() => invertMap(FALLBACK_ROLE_TO_PACK));
  const [packsByRole, setPacksByRole] = useState<
    Record<string, { primary: string[]; shared: string[]; all_for_role: string[] }>
  >({});
  const [modelCatalog, setModelCatalog] = useState<Record<string, ModelOption[]>>(LLM_MODELS);
  const [parserMeta, setParserMeta] = useState<
    Record<string, { ready: boolean; label: string; needs_key: boolean; install_hint?: string }>
  >({});
  const [showAllPacks, setShowAllPacks] = useState(false);
  const [catalogReady, setCatalogReady] = useState(false);
  const [catalogError, setCatalogError] = useState<string | null>(null);

  // No silent defaults — user must pick.
  const [roleId, setRoleId] = useState("");
  const [customRole, setCustomRole] = useState("");
  const [level, setLevel] = useState<Level | "">("");
  const [packId, setPackId] = useState("");
  const [mode, setMode] = useState<PracticeMode | "">("");
  const [questionCount, setQuestionCount] = useState(6);
  const [jobDescription, setJobDescription] = useState("");
  const [resumeText, setResumeText] = useState("");
  const [resumeParser, setResumeParser] = useState<ResumeParser>("basic");
  const [stt, setStt] = useState<Provider | "">("");
  const [tts, setTts] = useState<Provider | "">("");
  const [llm, setLlm] = useState<LlmProvider | "">("");
  const [llmModel, setLlmModel] = useState("");
  const [creds, setCreds] = useState<Credentials>({});
  const [busy, setBusy] = useState(false);
  const [verifying, setVerifying] = useState(false);
  // Verification is tied to the exact providers/keys checked; any change invalidates it.
  const [verifiedKey, setVerifiedKey] = useState<string | null>(null);
  const [verifyMessage, setVerifyMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function loadCatalog() {
      setCatalogError(null);
      try {
        const [packsRes, rolesRes] = await Promise.race([
          Promise.all([api.packs(), api.roles()]),
          new Promise<never>((_, reject) => {
            window.setTimeout(() => reject(new Error("Timed out loading packs/roles from API")), 12_000);
          }),
        ]);
        if (cancelled) return;
        const loadedPacks = packsRes.packs?.length ? packsRes.packs : FALLBACK_PACKS;
        const loadedRoles = rolesRes.roles?.length ? rolesRes.roles : FALLBACK_ROLES;
        setPacks(loadedPacks);
        setRoles(loadedRoles);
        const map = rolesRes.role_to_pack ?? packsRes.role_to_pack ?? FALLBACK_ROLE_TO_PACK;
        setRoleToPack(map);
        setPackToRole(rolesRes.pack_to_role ?? invertMap(map));
        setPacksByRole(rolesRes.packs_by_role ?? {});

        // Deep-link from Insights only — still require user to confirm via Next.
        const qRole = searchParams.get("role");
        const qPack = searchParams.get("pack");
        let storedRole = "";
        let storedPack = "";
        let storedJd = "";
        try {
          storedRole = sessionStorage.getItem("oi_prep_role_id") ?? "";
          storedPack = sessionStorage.getItem("oi_prep_pack") ?? "";
          storedJd = sessionStorage.getItem("oi_prep_jd") ?? "";
        } catch {
          /* ignore */
        }
        const nextRole =
          (qRole && loadedRoles.some((r) => r.id === qRole) ? qRole : "") ||
          (storedRole && loadedRoles.some((r) => r.id === storedRole) ? storedRole : "");
        const nextPack =
          (qPack && loadedPacks.some((p) => p.id === qPack) ? qPack : "") ||
          (storedPack && loadedPacks.some((p) => p.id === storedPack) ? storedPack : "") ||
          (nextRole ? map[nextRole] ?? "" : "");
        if (nextRole) setRoleId(nextRole);
        if (nextPack && loadedPacks.some((p) => p.id === nextPack)) setPackId(nextPack);
        if (storedJd && (searchParams.get("jd") === "1" || qPack || qRole)) {
          setJobDescription(storedJd);
        }
        setCatalogReady(true);
      } catch (err) {
        if (cancelled) return;
        setCatalogError(err instanceof Error ? err.message : "Could not load roles / packs from API");
        setPacks(FALLBACK_PACKS);
        setRoles(FALLBACK_ROLES);
        setRoleToPack(FALLBACK_ROLE_TO_PACK);
        setPackToRole(invertMap(FALLBACK_ROLE_TO_PACK));
        setCatalogReady(true);
      }
    }

    void loadCatalog();
    api.providers().then((res) => { if (!cancelled) setProviders(res); }).catch(() => undefined);
    api.models().then((res) => {
      if (!cancelled && res.models) setModelCatalog(res.models as Record<string, ModelOption[]>);
    }).catch(() => undefined);
    api.parsers().then((res) => {
      if (cancelled) return;
      setParserMeta(res.parsers);
      if (res.parsers.docling?.ready) setResumeParser("docling");
    }).catch(() => undefined);

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams.toString()]);

  const providerKey = JSON.stringify([llm, llmModel, stt, tts, creds]);
  const verified = verifiedKey === providerKey;

  function onLlmChange(next: LlmProvider | "") {
    setLlm(next);
    const models = next ? (modelCatalog[next] ?? LLM_MODELS[next] ?? []) : [];
    setLlmModel(models[0]?.id ?? "");
  }

  const filteredPacks = useMemo(() => {
    if (!roleId) return [];
    if (showAllPacks || !packsByRole[roleId] || packs.length === 0) return packs;
    const allow = new Set(packsByRole[roleId].all_for_role);
    const matched = packs.filter((p) => allow.has(p.id));
    if (matched.length && packId && !matched.some((p) => p.id === packId)) {
      const current = packs.find((p) => p.id === packId);
      return current ? [current, ...matched] : matched;
    }
    return matched.length ? matched : packs;
  }, [packs, packsByRole, roleId, showAllPacks, packId]);

  const selectedPack = packs.find((p) => p.id === packId);
  const roleLabel = useMemo(() => {
    if (roleId === "other") return customRole.trim();
    return roles.find((r) => r.id === roleId)?.label ?? "";
  }, [roleId, customRole, roles]);

  const modelOptions = llm ? (modelCatalog[llm] ?? LLM_MODELS[llm] ?? []) : [];

  const step1Ok =
    Boolean(roleId) &&
    (roleId !== "other" || customRole.trim().length >= 2) &&
    Boolean(packId) &&
    Boolean(mode) &&
    Boolean(level) &&
    questionCount >= 3 &&
    questionCount <= 12;

  const step2Ok = resumeText.trim().length >= 20 && jobDescription.trim().length >= 20;

  const step3Ready =
    llm !== "" &&
    stt !== "" &&
    tts !== "" &&
    (llm === "mock" || Boolean(keyForLlm(llm, creds).trim())) &&
    (llm === "mock" || Boolean(llmModel)) &&
    (stt === "mock" || Boolean(keyForVoice(stt, creds).trim())) &&
    (tts === "mock" || Boolean(keyForVoice(tts, creds).trim()));

  const step3Ok = step3Ready && verified;

  function onRoleChange(nextRole: string) {
    setRoleId(nextRole);
    const mapped = roleToPack[nextRole];
    if (mapped && packs.some((p) => p.id === mapped)) {
      setPackId(mapped);
    } else {
      setPackId("");
    }
  }

  function onPackChange(nextPack: string) {
    setPackId(nextPack);
    const mappedRole = packToRole[nextPack];
    if (mappedRole && roles.some((r) => r.id === mappedRole)) {
      setRoleId(mappedRole);
    }
  }

  function setCred<K extends keyof Credentials>(key: K, value: string) {
    setCreds((prev) => ({ ...prev, [key]: value }));
  }

  async function onResume(file: File | null) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const parsed = await api.parseResume(file, resumeParser, creds.nvidia_api_key ?? "");
      setResumeText(parsed.text);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resume parse failed");
    } finally {
      setBusy(false);
    }
  }

  function goNext() {
    setError(null);
    if (step === 1) {
      if (!step1Ok) {
        setError("Pick role, pack, mode, and level before continuing.");
        return;
      }
      setStep(2);
      return;
    }
    if (step === 2) {
      if (!step2Ok) {
        setError("Paste both resume and job description (at least a few sentences each).");
        return;
      }
      setStep(3);
    }
  }

  function goBack() {
    setError(null);
    if (step === 2) setStep(1);
    if (step === 3) setStep(2);
  }

  async function onVerify() {
    if (!step3Ready || !llm || !stt || !tts) {
      setError("Choose LLM, STT, and TTS — and add keys for any non-mock provider.");
      return;
    }
    setVerifying(true);
    setError(null);
    setVerifyMessage(null);
    try {
      const result = await api.verifyProviders({
        llm_provider: llm,
        llm_model: llm === "mock" ? "" : llmModel,
        stt_provider: stt,
        tts_provider: tts,
        credentials: {
          ...creds,
          llm_model: llm === "mock" ? "" : llmModel,
        },
      });
      setVerifiedKey(providerKey);
      setVerifyMessage(
        [result.llm.message, result.stt.message, result.tts.message].filter(Boolean).join(" · "),
      );
    } catch (err) {
      setVerifiedKey(null);
      setError(err instanceof Error ? err.message : "Provider check failed");
    } finally {
      setVerifying(false);
    }
  }

  async function onEnterRoom() {
    if (!step1Ok || !step2Ok || !step3Ok || !llm || !stt || !tts || !mode || !level) {
      setError("Finish every step and verify providers before entering the room.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const session = await api.createSession({
        role: roleLabel,
        level,
        track: trackForPack(packId),
        pack_id: packId,
        mode,
        job_description: jobDescription.trim(),
        resume_text: resumeText.trim(),
        question_count: questionCount,
        stt_provider: stt,
        tts_provider: tts,
        llm_provider: llm,
        llm_model: llm === "mock" ? "" : llmModel,
        resume_parser: resumeParser,
        credentials: {
          ...creds,
          llm_model: llm === "mock" ? "" : llmModel,
        },
        user_id: "local",
        require_verified: true,
      });
      navigate(`/room/${session.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start session");
    } finally {
      setBusy(false);
    }
  }

  const roleOptions = roles.length ? roles : FALLBACK_ROLES;

  return (
    <div className="section setup-form">
      <div className="setup-header">
        <div>
          <p className="eyebrow">Practice · step {step} of 3</p>
          <h2>Build a practice loop</h2>
          <p className="lede">
            Finish each step before the next. Nothing is pre-filled — or{" "}
            <Link to="/insights">paste a JD for a roadmap</Link> first.
          </p>
        </div>
        <Link className="btn secondary" to="/insights">JD roadmap</Link>
      </div>

      {catalogError && (
        <p className="error">{catalogError}</p>
      )}
      {!catalogReady && <p className="muted">Loading roles and packs…</p>}

      <ol className="wizard-steps" aria-label="Setup steps">
        <li className={step === 1 ? "active" : step > 1 ? "done" : ""}>1. Role &amp; pack</li>
        <li className={step === 2 ? "active" : step > 2 ? "done" : ""}>2. Resume &amp; JD</li>
        <li className={step === 3 ? "active" : ""}>3. Providers</li>
      </ol>

      <div className="setup-stack">
        {step === 1 && (
          <section className="panel setup-panel">
            <h3>Role &amp; interview pack</h3>
            <div className="setup-fields">
              <div className="grid-2">
                <label className="field">
                  Role
                  <select value={roleId} onChange={(e) => onRoleChange(e.target.value)}>
                    <option value="">Select a role…</option>
                    {roleOptions.map((role) => (
                      <option key={role.id} value={role.id}>{role.label}</option>
                    ))}
                  </select>
                </label>

                <label className="field">
                  Interview pack
                  <select
                    value={packId}
                    onChange={(e) => onPackChange(e.target.value)}
                    disabled={!roleId || filteredPacks.length === 0}
                  >
                    <option value="">
                      {!roleId ? "Select a role first…" : "Select a pack…"}
                    </option>
                    {filteredPacks.map((pack) => (
                      <option key={pack.id} value={pack.id}>
                        {pack.name}
                        {pack.depth === "starter" ? " (starter)" : ""}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              {roleId === "other" && (
                <label className="field">
                  Custom role title
                  <input
                    value={customRole}
                    onChange={(e) => setCustomRole(e.target.value)}
                    placeholder="Your exact role title"
                  />
                </label>
              )}

              <label className="check-row">
                <input
                  type="checkbox"
                  checked={showAllPacks}
                  onChange={(e) => setShowAllPacks(e.target.checked)}
                  disabled={!roleId}
                />
                Show all packs
              </label>

              {selectedPack && (
                <p className="muted pack-blurb">
                  {selectedPack.description}
                  {selectedPack.rounds?.length ? ` · Rounds: ${selectedPack.rounds.join(", ")}` : ""}
                  {selectedPack.depth === "starter"
                    ? " · Starter pack: built from shared templates. With an LLM provider, questions are tailored to your resume and JD; offline it uses the generic bank. Contributions welcome."
                    : ""}
                </p>
              )}

              <div className="grid-3">
                <label className="field">
                  Mode
                  <select value={mode} onChange={(e) => setMode(e.target.value as PracticeMode | "")}>
                    <option value="">Select mode…</option>
                    {MODES.map((item) => (
                      <option key={item} value={item}>
                        {item === "learn" ? "Learn (coaching)" : item === "drill" ? "Drill (reps)" : "Mock (no hints)"}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  Level
                  <select value={level} onChange={(e) => setLevel(e.target.value as Level | "")}>
                    <option value="">Select level…</option>
                    {LEVELS.map((item) => (
                      <option key={item} value={item}>{item}</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  Questions
                  <input
                    type="number"
                    min={3}
                    max={12}
                    value={questionCount}
                    onChange={(e) => setQuestionCount(Number(e.target.value))}
                  />
                </label>
              </div>
            </div>
          </section>
        )}

        {step === 2 && (
          <section className="panel setup-panel">
            <h3>Resume &amp; job description</h3>
            <div className="setup-fields">
              <label className="field">
                Resume parser
                <select value={resumeParser} onChange={(e) => setResumeParser(e.target.value as ResumeParser)}>
                  {PARSERS.map((parser) => {
                    const meta = parserMeta[parser];
                    const ready = meta?.ready ?? parser === "basic";
                    return (
                      <option key={parser} value={parser}>
                        {meta?.label ?? parser}{ready ? "" : " (setup needed)"}
                      </option>
                    );
                  })}
                </select>
              </label>
              {resumeParser === "nvidia" && (
                <label className="field">
                  NVIDIA API key
                  <input
                    type="password"
                    value={creds.nvidia_api_key ?? ""}
                    onChange={(e) => setCred("nvidia_api_key", e.target.value)}
                  />
                </label>
              )}
              <label className="field">
                Resume file
                <input type="file" accept=".pdf,.txt,.md,.docx" onChange={(e) => onResume(e.target.files?.[0] ?? null)} />
              </label>
              <label className="field">
                Resume text <span className="req">required</span>
                <textarea
                  value={resumeText}
                  onChange={(e) => setResumeText(e.target.value)}
                  placeholder="Paste your resume (or upload above)."
                  rows={6}
                />
              </label>
              <label className="field">
                Job description <span className="req">required</span>
                <textarea
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste the company JD for this interview."
                  rows={6}
                />
              </label>
              <p className="muted" style={{ margin: 0 }}>
                Both fields need real content (≥ 20 characters). Empty fields block the next step.
              </p>
            </div>
          </section>
        )}

        {step === 3 && (
          <section className="panel setup-panel">
            <h3>Providers</h3>
            <p className="muted" style={{ marginTop: 0 }}>
              Pick explicitly. Non-mock providers are never silently swapped to mock — verify the key first.
            </p>
            <div className="setup-fields">
              <div className="grid-2">
                <label className="field">
                  LLM provider
                  <select
                    value={llm}
                    onChange={(e) => onLlmChange(e.target.value as LlmProvider | "")}
                  >
                    <option value="">Select LLM…</option>
                    {LLMS.map((provider) => {
                      const envReady = providers?.llm?.[provider] ?? false;
                      return (
                        <option key={provider} value={provider}>
                          {provider}
                          {provider !== "mock" && !envReady ? " (needs key)" : ""}
                        </option>
                      );
                    })}
                  </select>
                </label>
                {llm && llm !== "mock" && (
                  <label className="field">
                    Model
                    <select value={llmModel} onChange={(e) => setLlmModel(e.target.value)}>
                      <option value="">Select model…</option>
                      {modelOptions.map((model) => (
                        <option key={model.id} value={model.id}>{model.label}</option>
                      ))}
                    </select>
                  </label>
                )}
              </div>

              {llm === "deepseek" && (
                <label className="field">
                  DeepSeek API key <span className="req">required</span>
                  <input type="password" value={creds.deepseek_api_key ?? ""} onChange={(e) => setCred("deepseek_api_key", e.target.value)} />
                </label>
              )}
              {llm === "openrouter" && (
                <label className="field">
                  OpenRouter API key <span className="req">required</span>
                  <input type="password" value={creds.openrouter_api_key ?? ""} onChange={(e) => setCred("openrouter_api_key", e.target.value)} />
                </label>
              )}
              {llm === "groq" && (
                <label className="field">
                  Groq API key <span className="req">required</span>
                  <input type="password" value={creds.groq_api_key ?? ""} onChange={(e) => setCred("groq_api_key", e.target.value)} />
                </label>
              )}
              {llm === "openai" && (
                <label className="field">
                  OpenAI API key <span className="req">required</span>
                  <input type="password" value={creds.openai_api_key ?? ""} onChange={(e) => setCred("openai_api_key", e.target.value)} />
                </label>
              )}
              {llm === "ollama" && (
                <label className="field">
                  Ollama base URL
                  <input value={creds.ollama_base_url ?? ""} onChange={(e) => setCred("ollama_base_url", e.target.value)} placeholder="http://127.0.0.1:11434" />
                </label>
              )}

              <div className="grid-2">
                <label className="field">
                  Speech-to-text
                  <select value={stt} onChange={(e) => setStt(e.target.value as Provider | "")}>
                    <option value="">Select STT…</option>
                    {VOICE.map((provider) => (
                      <option key={`stt-${provider}`} value={provider}>{provider}</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  Text-to-speech
                  <select value={tts} onChange={(e) => setTts(e.target.value as Provider | "")}>
                    <option value="">Select TTS…</option>
                    {VOICE.map((provider) => (
                      <option key={`tts-${provider}`} value={provider}>{provider}</option>
                    ))}
                  </select>
                </label>
              </div>

              {(stt === "deepgram" || tts === "deepgram") && (
                <label className="field">
                  Deepgram API key <span className="req">required</span>
                  <input type="password" value={creds.deepgram_api_key ?? ""} onChange={(e) => setCred("deepgram_api_key", e.target.value)} />
                </label>
              )}
              {(stt === "cartesia" || tts === "cartesia") && (
                <label className="field">
                  Cartesia API key <span className="req">required</span>
                  <input type="password" value={creds.cartesia_api_key ?? ""} onChange={(e) => setCred("cartesia_api_key", e.target.value)} />
                </label>
              )}
              {(stt === "elevenlabs" || tts === "elevenlabs") && (
                <label className="field">
                  ElevenLabs API key <span className="req">required</span>
                  <input type="password" value={creds.elevenlabs_api_key ?? ""} onChange={(e) => setCred("elevenlabs_api_key", e.target.value)} />
                </label>
              )}

              {stt === "mock" && (
                <p className="muted" style={{ margin: 0 }}>
                  Mock STT does not invent answers — you will type in the room.
                </p>
              )}

              <div className="cta-row">
                <button
                  className="btn secondary"
                  type="button"
                  disabled={!step3Ready || verifying}
                  onClick={() => void onVerify()}
                >
                  {verifying ? "Checking…" : verified ? "Re-check providers" : "Verify providers"}
                </button>
                {verified && verifyMessage && <span className="pill ok-pill">{verifyMessage}</span>}
              </div>
            </div>
          </section>
        )}
      </div>

      {error && <p className="error">{error}</p>}

      <div className="cta-row setup-cta">
        {step > 1 && (
          <button className="btn secondary" type="button" onClick={goBack} disabled={busy}>
            Back
          </button>
        )}
        {step < 3 ? (
          <button
            className="btn teal"
            type="button"
            disabled={busy || (step === 1 ? !step1Ok : !step2Ok)}
            onClick={goNext}
          >
            Next
          </button>
        ) : (
          <button
            className="btn teal"
            type="button"
            disabled={busy || !step3Ok}
            onClick={() => void onEnterRoom()}
          >
            {busy ? "Starting…" : "Enter the room"}
          </button>
        )}
        <span className="muted setup-sync">
          {roleLabel || "No role"} · {selectedPack?.name || "No pack"}
          {step === 3 && !verified ? " · verify providers" : ""}
        </span>
      </div>
    </div>
  );
}
