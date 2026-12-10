"""Observable signals in a spoken/typed answer.

Shared by the offline interviewer policy and the offline evaluator so both reason
about the same things: structure, evidence, ownership, reasoning, hedging and
length fit. These are *signals*, not a grade — the report says so.

Why not word count: rewarding length rewards rambling, which is the exact failure
mode candidates are here to fix (and a known bias of LLM judges too).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Target spoken length by question kind, in words (~130 wpm speaking pace).
# (min, max): below min is thin, above max is rambling.
WORD_BANDS: dict[str, tuple[int, int]] = {
    "hr": (60, 260),
    "warmup": (60, 300),
    "behavioral": (90, 330),
    "resume_defence": (70, 300),
    "technical": (60, 340),
    "system_design": (110, 450),
    "case": (90, 400),
    "code_review": (50, 300),
    "screen": (50, 220),
    "closing": (20, 160),
}

# Default soft time budget per kind, in seconds. Shown as a guide in the room.
TIME_BUDGETS: dict[str, int] = {
    "hr": 120,
    "warmup": 120,
    "behavioral": 150,
    "resume_defence": 150,
    "technical": 180,
    "system_design": 300,
    "case": 240,
    "code_review": 180,
    "screen": 90,
    "closing": 90,
}

_HEDGES = re.compile(
    r"\b(basically|kind of|sort of|i guess|i think|probably|maybe|somehow|stuff like that|"
    r"and so on|etc\.?|just use|you know)\b",
    re.I,
)
_FILLERS = re.compile(r"\b(um+|uh+|erm|like,)\s", re.I)
_REASONING = re.compile(
    r"\b(because|so that|trade-?offs?|instead of|rather than|alternative|the downside|"
    r"the risk|which means|therefore|the reason|chose|decided)\b",
    re.I,
)
_METRIC = re.compile(
    r"(\d+(\.\d+)?\s*(%|x|ms|s\b|seconds|minutes|hours|days|weeks|users|requests|rps|qps|k\b|m\b|gb|mb))"
    r"|(\bfrom\s+\d[\d,.]*\s+to\s+\d)|(\b\d[\d,.]{1,}\b)",
    re.I,
)
_RESULT = re.compile(
    r"\b(result(ed)?|outcome|impact|reduced|improved|increased|cut|saved|shipped|launched|"
    r"delivered|grew|dropped|fixed)\b",
    re.I,
)
_CONTEXT = re.compile(r"\b(when|at the time|during|in my|on a project|our team|the situation|we had)\b", re.I)
_REFLECTION = re.compile(
    r"\b(learn(ed|t)|lesson|differently|next time|in hindsight|mistake|would change|retro)\b", re.I
)
_EXAMPLE = re.compile(r"\b(for example|for instance|e\.g\.|such as|in one case|specifically)\b", re.I)
_I = re.compile(r"\b(I|I'm|I've|I'd|my)\b")
_WE = re.compile(r"\b(we|we're|we've|our|the team)\b", re.I)
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


@dataclass
class Signals:
    words: int
    band: tuple[int, int]
    length_fit: str  # thin | ok | long
    has_metric: bool
    has_reasoning: bool
    has_result: bool
    has_context: bool
    has_reflection: bool
    has_example: bool
    i_count: int
    we_count: int
    hedges: list[str] = field(default_factory=list)
    filler_count: int = 0
    words_per_minute: int = 0

    @property
    def ownership_clear(self) -> bool:
        return self.i_count >= 2 and self.i_count >= self.we_count // 2

    @property
    def hedge_heavy(self) -> bool:
        return len(self.hedges) >= max(2, self.words // 80)

    @property
    def star_parts(self) -> int:
        return sum([self.has_context, self.ownership_clear, self.has_result or self.has_metric])


def kind_key(kind: str) -> str:
    kind = (kind or "technical").lower()
    return kind if kind in WORD_BANDS else "technical"


def time_budget(kind: str) -> int:
    return TIME_BUDGETS[kind_key(kind)]


def analyze(answer: str, kind: str = "technical", seconds: float | None = None) -> Signals:
    text = " ".join((answer or "").split())
    words = len(text.split()) if text else 0
    band = WORD_BANDS[kind_key(kind)]
    if words < band[0]:
        fit = "thin"
    elif words > band[1]:
        fit = "long"
    else:
        fit = "ok"
    hedges = sorted({m.group(0).lower() for m in _HEDGES.finditer(text)})
    wpm = int(words / (seconds / 60)) if seconds and seconds >= 5 else 0
    return Signals(
        words=words,
        band=band,
        length_fit=fit,
        has_metric=bool(_METRIC.search(text)),
        has_reasoning=bool(_REASONING.search(text)),
        has_result=bool(_RESULT.search(text)),
        has_context=bool(_CONTEXT.search(text)),
        has_reflection=bool(_REFLECTION.search(text)),
        has_example=bool(_EXAMPLE.search(text)),
        i_count=len(_I.findall(text)),
        we_count=len(_WE.findall(text)),
        hedges=hedges,
        filler_count=len(_FILLERS.findall(text + " ")),
        words_per_minute=wpm,
    )


def evidence_sentence(answer: str, max_len: int = 180) -> str:
    """Pick a verbatim sentence that carries the most evidence (metric, reasoning)."""
    text = " ".join((answer or "").split())
    if not text:
        return ""
    sentences = [s for s in _SENTENCE.split(text) if s.strip()] or [text]

    def weight(s: str) -> int:
        return 2 * bool(_METRIC.search(s)) + bool(_REASONING.search(s)) + bool(_RESULT.search(s))

    best = max(sentences, key=lambda s: (weight(s), len(s) <= max_len, -abs(len(s) - 120)))
    return best if len(best) <= max_len else best[: max_len - 1].rstrip() + "…"


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def is_verbatim(quote: str, answer: str) -> bool:
    """True when the quote (ignoring punctuation/case/ellipsis) appears in the answer."""
    q = normalize(quote.replace("…", " ").replace("...", " "))
    if len(q) < 8:
        return False
    return q in normalize(answer)
