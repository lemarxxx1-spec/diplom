from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from services.session import (
    TestSession,
    attempt_efficiency,
    olympiad_grade,
    session_correct_pct,
)

ROOT = Path(__file__).resolve().parents[1]
HISTORY_PATH = ROOT / "data" / "olympiad_attempts.json"


@dataclass
class OlympiadAttempt:
    started_at: str
    lesson_id: str
    grade: int
    correct_pct: int
    total_time_sec: int
    efficiency: str
    answers: list[dict]

    @classmethod
    def from_session(cls, session: TestSession) -> OlympiadAttempt:
        dt = session.started_at
        started = (
            f"{dt.day:02d}.{dt.month:02d}.{dt.year} "
            f"{dt.hour}:{dt.minute:02d}:{dt.second:02d}"
        )
        return cls(
            started_at=started,
            lesson_id=session.lesson_id,
            grade=olympiad_grade(session),
            correct_pct=session_correct_pct(session),
            total_time_sec=session.total_time_sec,
            efficiency=attempt_efficiency(session),
            answers=[
                {
                    "task_id": a.task_id,
                    "task_type": a.task_type,
                    "complexity": a.complexity,
                    "time_sec": a.time_sec,
                    "is_correct": a.is_correct,
                }
                for a in session.answers
            ],
        )


def _load_all() -> dict:
    if not HISTORY_PATH.exists():
        return {}
    try:
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_all(data: dict) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def save_attempt(user_key: str, session: TestSession) -> None:
    if session.mode not in ("olympiad", "training", "diag") or not session.answers:
        return
    data = _load_all()
    attempts = data.setdefault(user_key, [])
    attempts.insert(0, asdict(OlympiadAttempt.from_session(session)))
    _save_all(data)


def load_attempts(user_key: str) -> list[dict]:
    return deepcopy(_load_all().get(user_key, []))
