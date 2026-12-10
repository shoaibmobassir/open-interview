from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from app.config import Settings
from app.models import Drill, SkillNode, SkillProfile


def _db_path(settings: Settings) -> Path:
    root = Path(__file__).resolve().parents[2]
    data = root / settings.data_dir
    data.mkdir(parents=True, exist_ok=True)
    return data / "skills.sqlite3"


def _connect(settings: Settings) -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path(settings))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS skills (
            user_id TEXT NOT NULL,
            competency TEXT NOT NULL,
            mastery REAL NOT NULL DEFAULT 0.4,
            evidence TEXT NOT NULL DEFAULT '[]',
            failure_patterns TEXT NOT NULL DEFAULT '[]',
            last_evaluated REAL NOT NULL DEFAULT 0,
            next_review REAL NOT NULL DEFAULT 0,
            consistency REAL NOT NULL DEFAULT 0.5,
            PRIMARY KEY (user_id, competency)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS drills (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            competency TEXT NOT NULL,
            prompt TEXT NOT NULL,
            why TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            created_at REAL NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def get_profile(settings: Settings, user_id: str = "local") -> SkillProfile:
    with _connect(settings) as conn:
        rows = conn.execute("SELECT * FROM skills WHERE user_id = ?", (user_id,)).fetchall()
        pending = conn.execute(
            "SELECT id, competency, prompt, why FROM drills WHERE user_id = ? AND completed = 0 ORDER BY created_at DESC LIMIT 10",
            (user_id,),
        ).fetchall()
    skills = [
        SkillNode(
            competency=row["competency"],
            mastery=float(row["mastery"]),
            evidence=json.loads(row["evidence"] or "[]"),
            failure_patterns=json.loads(row["failure_patterns"] or "[]"),
            last_evaluated=float(row["last_evaluated"] or 0),
            next_review=float(row["next_review"] or 0),
            consistency=float(row["consistency"] or 0.5),
        )
        for row in rows
    ]
    focus = sorted(skills, key=lambda s: s.mastery)[:3]
    return SkillProfile(
        user_id=user_id,
        skills=skills,
        focus=[s.competency for s in focus],
        pending_drills=[
            Drill(id=r["id"], competency=r["competency"], prompt=r["prompt"], why=r["why"])
            for r in pending
        ],
    )


def apply_report(
    settings: Settings,
    *,
    user_id: str,
    competencies: list[tuple[str, int, list[str]]],
    drills: list[Drill],
) -> SkillProfile:
    """competencies: list of (name, score_0_100, failure_notes)."""
    now = time.time()
    with _connect(settings) as conn:
        for name, score, failures in competencies:
            mastery = max(0.05, min(0.98, score / 100.0))
            row = conn.execute(
                "SELECT * FROM skills WHERE user_id = ? AND competency = ?",
                (user_id, name),
            ).fetchone()
            if row:
                prev = float(row["mastery"])
                blended = 0.6 * mastery + 0.4 * prev
                patterns = json.loads(row["failure_patterns"] or "[]")
                for f in failures:
                    if f and f not in patterns:
                        patterns.append(f)
                patterns = patterns[-8:]
                evidence = json.loads(row["evidence"] or "[]")
                evidence.append({"ts": now, "score": score})
                evidence = evidence[-20:]
                consistency = 1.0 - abs(mastery - prev)
                conn.execute(
                    """
                    UPDATE skills
                    SET mastery = ?, evidence = ?, failure_patterns = ?, last_evaluated = ?,
                        next_review = ?, consistency = ?
                    WHERE user_id = ? AND competency = ?
                    """,
                    (
                        blended,
                        json.dumps(evidence),
                        json.dumps(patterns),
                        now,
                        now + 2 * 86400,
                        consistency,
                        user_id,
                        name,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO skills (user_id, competency, mastery, evidence, failure_patterns,
                                        last_evaluated, next_review, consistency)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        name,
                        mastery,
                        json.dumps([{"ts": now, "score": score}]),
                        json.dumps(failures[:5]),
                        now,
                        now + 2 * 86400,
                        0.5,
                    ),
                )

        for drill in drills[:5]:
            conn.execute(
                """
                INSERT OR REPLACE INTO drills (id, user_id, competency, prompt, why, completed, created_at)
                VALUES (?, ?, ?, ?, ?, 0, ?)
                """,
                (drill.id, user_id, drill.competency, drill.prompt, drill.why, now),
            )
        conn.commit()
    return get_profile(settings, user_id)


def complete_drill(settings: Settings, drill_id: str, user_id: str = "local") -> SkillProfile:
    now = time.time()
    with _connect(settings) as conn:
        row = conn.execute(
            "SELECT competency FROM drills WHERE id = ? AND user_id = ?",
            (drill_id, user_id),
        ).fetchone()
        if not row:
            raise KeyError("Drill not found")
        conn.execute(
            "UPDATE drills SET completed = 1 WHERE id = ? AND user_id = ?",
            (drill_id, user_id),
        )
        skill = conn.execute(
            "SELECT mastery FROM skills WHERE user_id = ? AND competency = ?",
            (user_id, row["competency"]),
        ).fetchone()
        if skill:
            boosted = min(0.98, float(skill["mastery"]) + 0.04)
            conn.execute(
                "UPDATE skills SET mastery = ?, next_review = ? WHERE user_id = ? AND competency = ?",
                (boosted, now + 3 * 86400, user_id, row["competency"]),
            )
        conn.commit()
    return get_profile(settings, user_id)
