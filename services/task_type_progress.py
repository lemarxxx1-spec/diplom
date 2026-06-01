from __future__ import annotations

import json
from pathlib import Path

from services.session import TestSession
from ui.norms import grade_from_percent

ROOT = Path(__file__).resolve().parents[1]
PROGRESS_PATH = ROOT / "data" / "task_type_progress.json"


def _load_all() -> dict:
    if not PROGRESS_PATH.exists():
        return {"users": {}}
    try:
        data = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"users": {}}
    return data


def _save_all(data: dict) -> None:
    PROGRESS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_type_grade(user_key: str, task_type: str) -> int | None:
    users = _load_all().get("users", {})
    val = users.get(user_key, {}).get(task_type)
    return int(val) if val is not None else None


def save_type_grade(user_key: str, task_type: str, grade: int) -> None:
    if not task_type or grade < 2:
        return
    data = _load_all()
    users = data.setdefault("users", {})
    entry = users.setdefault(user_key, {})
    prev = entry.get(task_type)
    if prev is None or grade > int(prev):
        entry[task_type] = grade
        _save_all(data)


def save_session_task_types(user_key: str, session: TestSession) -> None:
    if not session.answers:
        return
    stats: dict[str, list[bool]] = {}
    for ans in session.answers:
        key = ans.task_type.strip()
        if not key:
            continue
        stats.setdefault(key, []).append(ans.is_correct)
    for task_type, results in stats.items():
        grade = grade_from_percent(sum(results), len(results))
        save_type_grade(user_key, task_type, grade)
