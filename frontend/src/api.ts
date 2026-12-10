const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8789";

export type Level = "intern" | "junior" | "mid" | "senior" | "staff";
export type Track = "mixed" | "behavioral" | "technical" | "resume_defence";
export type PracticeMode = "learn" | "drill" | "mock";
export type Provider = "mock" | "deepgram" | "cartesia" | "elevenlabs";
export type LlmProvider = "mock" | "deepseek" | "openrouter" | "groq" | "openai" | "ollama";
export type ResumeParser = "basic" | "docling" | "nvidia";

export type Credentials = {
  deepseek_api_key?: string;
  openrouter_api_key?: string;
  groq_api_key?: string;
  openai_api_key?: string;
  deepgram_api_key?: string;
  cartesia_api_key?: string;
  elevenlabs_api_key?: string;
  nvidia_api_key?: string;
  llm_model?: string;
  evaluator_model?: string;
  ollama_base_url?: string;
};

export type Question = {
  id: string;
  kind: string;
  prompt: string;
  competency: string;
  follow_up_hint: string;
  claim_text?: string;
  round?: string;
  time_limit_seconds?: number;
};

export type Exchange = {
  prompt: string;
  answer: string;
  seconds: number;
  is_follow_up: boolean;
};

export type Turn = {
  question_id: string;
  question: string;
  answer: string;
  follow_ups: string[];
  competency?: string;
  kind?: string;
  intents?: string[];
  exchanges?: Exchange[];
  seconds?: number;
};

export type Session = {
  id: string;
  role: string;
  level: Level;
  track: Track;
  pack_id: string;
  mode: PracticeMode;
  llm_provider: LlmProvider;
  stt_provider: Provider;
  tts_provider: Provider;
  questions: Question[];
  current_index: number;
  status: string;
  turns: Turn[];
  active_followup_count: number;
  last_intent: string;
  analysis?: string;
  rounds?: string[];
  agent_notes?: string[];
  created_at?: number;
  has_report?: boolean;
};

export type SessionSummary = {
  id: string;
  role: string;
  pack_id: string;
  mode: PracticeMode;
  status: string;
  created_at: number;
  overall: number | null;
};

export type Pack = {
  id: string;
  name: string;
  description: string;
  duration_minutes: number;
  modes: string[];
  role: string;
  experience: string;
  rounds?: string[];
  allow_custom_role?: boolean;
  source?: string;
  depth?: "curated" | "starter";
  question_bank_size?: number;
};

export type RolePreset = { id: string; label: string };

export type ProviderStatus = {
  stt: Record<string, boolean>;
  tts: Record<string, boolean>;
  llm: Record<string, boolean>;
  llm_configured: boolean;
  defaults: { stt: string; tts: string; llm?: string; resume_parser?: string };
};

export type Drill = {
  id: string;
  competency: string;
  prompt: string;
  why: string;
};

export type Report = {
  overall: number;
  summary: string;
  dimensions: { name: string; score: number; note: string }[];
  strengths: string[];
  gaps: string[];
  next_steps: string[];
  model_answers: { question: string; better_answer: string }[];
  turn_evidence: {
    question_id: string;
    question: string;
    competency: string;
    technical_score: number;
    communication_score: number;
    seconds?: number;
    words?: number;
    items: {
      demonstrated: string[];
      missing: string[];
      quote: string;
      recommended_drill: Drill;
    }[];
  }[];
  drills: Drill[];
  scoring?: "llm" | "signals";
  scored_at?: number;
};

export type SkillProfile = {
  user_id: string;
  skills: {
    competency: string;
    mastery: number;
    failure_patterns: string[];
    next_review: number;
  }[];
  focus: string[];
  pending_drills: Drill[];
};

export type JdInsights = {
  source: string;
  summary: string;
  company_profile: {
    name?: string;
    stage: string;
    domain: string;
    culture_signals: string[];
    must_haves?: string[];
    nice_to_haves?: string[];
  };
  detected_role: {
    id: string;
    label: string;
    confidence: number;
    level_hint: string;
  };
  suggested_pack: {
    id: string;
    name: string;
    rounds: string[];
  };
  topics: { name: string; priority: string; why: string }[];
  question_types: {
    type: string;
    likelihood: string;
    examples: string[];
    how_to_prep: string;
  }[];
  interview_format?: { round: string; focus: string; tip: string }[];
  checklist?: string[];
  roadmap: { day_range: string; focus: string; actions: string[] }[];
  also_ask: string[];
  suggested_packs: { id: string; name: string; why: string }[];
};

/** Offline fallback so Role / Pack selects never render empty. */
export const FALLBACK_ROLES: RolePreset[] = [
  { id: "software-engineer", label: "Software Engineer" },
  { id: "backend-engineer", label: "Backend Engineer" },
  { id: "frontend-engineer", label: "Frontend Engineer" },
  { id: "fullstack-engineer", label: "Full-Stack Engineer" },
  { id: "ai-engineer", label: "AI Engineer" },
  { id: "ml-engineer", label: "ML Engineer" },
  { id: "data-scientist", label: "Data Scientist" },
  { id: "data-analyst", label: "Data Analyst" },
  { id: "data-engineer", label: "Data Engineer" },
  { id: "devops-engineer", label: "DevOps / SRE" },
  { id: "security-engineer", label: "Security Engineer" },
  { id: "cloud-engineer", label: "Cloud Engineer" },
  { id: "mobile-engineer", label: "Mobile Engineer" },
  { id: "sdet", label: "QA / SDET" },
  { id: "product-manager", label: "Product Manager" },
  { id: "product-designer", label: "Product Designer" },
  { id: "consultant", label: "Consultant" },
  { id: "solutions-engineer", label: "Solutions Engineer" },
  { id: "embedded-engineer", label: "Embedded Engineer" },
  { id: "research-scientist", label: "Research Scientist" },
  { id: "campus-candidate", label: "Campus / Fresher" },
  { id: "other", label: "Other (write your own)" },
];

export const FALLBACK_ROLE_TO_PACK: Record<string, string> = {
  "software-engineer": "backend-fresher-theory",
  "backend-engineer": "backend-fresher-theory",
  "frontend-engineer": "frontend-engineer",
  "fullstack-engineer": "fullstack-engineer",
  "ai-engineer": "ai-engineer",
  "ml-engineer": "ml-engineer",
  "data-scientist": "data-scientist",
  "data-analyst": "data-analyst",
  "data-engineer": "data-engineer",
  "devops-engineer": "devops-sre",
  "security-engineer": "security-engineer",
  "cloud-engineer": "cloud-engineer",
  "mobile-engineer": "mobile-engineer",
  sdet: "qa-sdet",
  "product-manager": "product-manager",
  "product-designer": "product-designer",
  consultant: "consulting-case",
  "solutions-engineer": "sales-solutions",
  "embedded-engineer": "embedded-engineer",
  "research-scientist": "research-scientist",
  "campus-candidate": "campus-technical",
  other: "custom-other",
};

/** Minimal pack list so the Setup select works even before /api/packs returns. */
export const FALLBACK_PACKS: Pack[] = Object.entries(FALLBACK_ROLE_TO_PACK).map(([roleId, packId]) => {
  const role = FALLBACK_ROLES.find((r) => r.id === roleId);
  return {
    id: packId,
    name: role?.label ?? packId,
    description: `Practice pack for ${role?.label ?? packId}.`,
    duration_minutes: 40,
    modes: ["learn", "drill", "mock"],
    role: role?.label ?? packId,
    experience: "any",
    rounds: ["resume_defence", "technical", "behavioral"],
    source: "fallback",
  };
}).filter((pack, index, all) => all.findIndex((p) => p.id === pack.id) === index).concat([
  {
    id: "resume-defence",
    name: "Resume Defence",
    description: "Interrogate projects, metrics, and ownership claims.",
    duration_minutes: 30,
    modes: ["learn", "drill", "mock"],
    role: "general",
    experience: "any",
    rounds: ["resume_defence"],
    source: "fallback",
  },
  {
    id: "behavioral-star",
    name: "Behavioral STAR",
    description: "Structured storytelling with adaptive probes.",
    duration_minutes: 35,
    modes: ["learn", "drill", "mock"],
    role: "general",
    experience: "any",
    rounds: ["behavioral"],
    source: "fallback",
  },
  {
    id: "system-design",
    name: "System Design",
    description: "Requirements, APIs, scaling, and trade-offs.",
    duration_minutes: 45,
    modes: ["learn", "drill", "mock"],
    role: "Software Engineer",
    experience: "mid-to-senior",
    rounds: ["system_design"],
    source: "fallback",
  },
  {
    id: "campus-hr",
    name: "Campus HR Round",
    description: "Intro, motivation, and teamwork practice.",
    duration_minutes: 25,
    modes: ["learn", "drill", "mock"],
    role: "Campus Candidate",
    experience: "entry-level",
    rounds: ["hr", "behavioral"],
    source: "fallback",
  },
]);

function formatApiDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const parts = detail.map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object" && "msg" in item) {
        const loc = Array.isArray((item as { loc?: unknown }).loc)
          ? (item as { loc: unknown[] }).loc.filter((p) => p !== "body").join(".")
          : "";
        const msg = String((item as { msg: unknown }).msg);
        return loc ? `${loc}: ${msg}` : msg;
      }
      return JSON.stringify(item);
    });
    return parts.filter(Boolean).join("; ") || "Request failed";
  }
  if (detail && typeof detail === "object") return JSON.stringify(detail);
  return "Request failed";
}

// Calls that wait on an LLM, STT or document parser can take well over 25s.
const SLOW_MS = 150_000;

async function request<T>(path: string, init?: RequestInit, timeoutMs = 25_000): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  // Preserve caller signal if present.
  const external = init?.signal;
  if (external) {
    if (external.aborted) controller.abort();
    else external.addEventListener("abort", () => controller.abort(), { once: true });
  }
  try {
    const response = await fetch(`${API_BASE}${path}`, { ...init, signal: controller.signal });
    if (!response.ok) {
      let detail: unknown = response.statusText;
      try {
        const body = await response.json();
        detail = body.detail ?? body;
      } catch {
        /* ignore */
      }
      throw new Error(formatApiDetail(detail));
    }
    const contentType = response.headers.get("content-type") ?? "";
    if (contentType.includes("application/json")) return response.json();
    return response as unknown as T;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error(`Request timed out talking to API (${API_BASE}${path}). Is the server on :8789 running?`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export type ModelOption = { id: string; label: string };

/** Fallback only — prefer /api/models (verified Dec 2026). */
export const LLM_MODELS: Record<LlmProvider, ModelOption[]> = {
  mock: [{ id: "mock", label: "Mock (offline)" }],
  deepseek: [
    { id: "deepseek-flash", label: "DeepSeek V4.1 Flash" },
    { id: "deepseek-v4-pro", label: "DeepSeek V4 Pro" },
  ],
  openrouter: [
    { id: "openrouter/deepseek/deepseek-v4.1-flash-1017", label: "DeepSeek V4.1 Flash 1017" },
    { id: "openrouter/openai/gpt-6.2-sol", label: "GPT-6.2 Sol" },
    { id: "openrouter/google/gemini-4-hydrogen", label: "Gemini 4 Hydrogen" },
    { id: "openrouter/anthropic/claude-sonnet-5.5", label: "Claude Sonnet 5.5" },
    { id: "openrouter/meta-llama/llama-4-scout", label: "Llama 4 Scout" },
  ],
  groq: [
    { id: "llama-3.3-70b-versatile", label: "Llama 3.3 70B" },
    { id: "llama-3.1-8b-instant", label: "Llama 3.1 8B Instant" },
  ],
  openai: [
    { id: "gpt-6.2-sol", label: "GPT-6.2 Sol" },
    { id: "gpt-6-luna", label: "GPT-6 Luna" },
    { id: "gpt-6.2-astra", label: "GPT-6.2 Astra" },
  ],
  ollama: [
    { id: "qwen3.5", label: "Qwen 3.5" },
    { id: "qwen3.8", label: "Qwen 3.8" },
    { id: "gemma4", label: "Gemma 4" },
    { id: "llama4", label: "Llama 4" },
  ],
};

export const api = {
  health: () => request<{ ok: boolean; providers: ProviderStatus }>("/api/health"),
  providers: () => request<ProviderStatus>("/api/providers"),
  packs: () =>
    request<{ packs: Pack[]; role_to_pack: Record<string, string> }>("/api/packs"),
  roles: () =>
    request<{
      roles: RolePreset[];
      role_to_pack: Record<string, string>;
      pack_to_role: Record<string, string>;
      packs_by_role: Record<string, { primary: string[]; shared: string[]; all_for_role: string[] }>;
    }>("/api/roles"),
  models: (live = false) =>
    request<{
      models: Record<string, ModelOption[]>;
      verified: string;
      notes: Record<string, string | string[]>;
    }>(`/api/models${live ? "?live=true" : ""}`),
  parsers: () =>
    request<{
      parsers: Record<string, { ready: boolean; label: string; needs_key: boolean; install_hint?: string }>;
    }>("/api/parsers"),
  parseResume: async (file: File, parser: ResumeParser, nvidiaKey = "") => {
    const form = new FormData();
    form.append("file", file);
    form.append("parser", parser);
    if (nvidiaKey) form.append("nvidia_api_key", nvidiaKey);
    return request<{ text: string; chars: number; parser: string }>("/api/resume/parse", {
      method: "POST",
      body: form,
    }, SLOW_MS);
  },
  verifyProviders: (body: {
    llm_provider: LlmProvider;
    llm_model?: string;
    stt_provider: Provider;
    tts_provider: Provider;
    credentials?: Credentials;
  }) =>
    request<{
      ok: boolean;
      llm: { ok: boolean; provider: string; model?: string; message: string; sample?: string };
      stt: { ok: boolean; provider: string; message: string };
      tts: { ok: boolean; provider: string; message: string };
    }>("/api/providers/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }, SLOW_MS),
  createSession: (body: {
    role: string;
    level: Level;
    track: Track;
    pack_id: string;
    mode: PracticeMode;
    job_description: string;
    resume_text: string;
    question_count: number;
    stt_provider: Provider;
    tts_provider: Provider;
    llm_provider: LlmProvider;
    llm_model?: string;
    resume_parser?: ResumeParser;
    credentials?: Credentials;
    user_id?: string;
    require_verified?: boolean;
  }) =>
    request<Session>("/api/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }, SLOW_MS),
  getSession: (id: string) => request<Session>(`/api/sessions/${id}`),
  answer: (id: string, answer_text: string, request_follow_up = true, answer_seconds?: number) =>
    request<{
      transcript: string;
      follow_up: string | null;
      intent: string;
      reason: string;
      next_question: Question | null;
      done: boolean;
      session: Session;
    }>(`/api/sessions/${id}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answer_text, request_follow_up, answer_seconds }),
    }, SLOW_MS),
  transcribe: async (id: string, blob: Blob) => {
    const form = new FormData();
    // Safari records audio/mp4, Chrome/Firefox audio/webm — name the file to match.
    const ext = blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm";
    form.append("file", blob, `answer.${ext}`);
    return request<{ text: string; provider: string }>(`/api/sessions/${id}/transcribe`, {
      method: "POST",
      body: form,
    }, SLOW_MS);
  },
  speak: async (id: string, text: string) => {
    const response = await fetch(`${API_BASE}/api/sessions/${id}/speak`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) {
      const detail = await response.text();
      throw new Error(detail || "TTS failed");
    }
    return response.blob();
  },
  /** Scores once on the server; repeat calls return the stored report. */
  report: (id: string, force = false) =>
    request<Report>(`/api/sessions/${id}/report${force ? "?force=true" : ""}`, {
      method: "POST",
    }, SLOW_MS),
  sessions: (userId = "local") =>
    request<SessionSummary[]>(`/api/sessions?user_id=${encodeURIComponent(userId)}`),
  skills: (userId = "local") => request<SkillProfile>(`/api/skills/${userId}`),
  completeDrill: (drillId: string, userId = "local") =>
    request<SkillProfile>(`/api/drills/${drillId}/complete`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: userId }),
    }),
  analyzeJd: (body: {
    job_description: string;
    role_hint?: string;
    level?: Level;
    llm_provider?: LlmProvider;
    llm_model?: string;
    credentials?: Credentials;
  }) =>
    request<JdInsights>("/api/insights/jd", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }, SLOW_MS),
};
