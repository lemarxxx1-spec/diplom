from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRESS_PATH = ROOT / "data" / "lesson_progress.json"


def _load_all() -> dict:
    if not PROGRESS_PATH.exists():
        return {"users": {}}
    try:
        data = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"users": {}}
    if "users" not in data:
        data = {"users": data}
    return data


def _save_all(data: dict) -> None:
    PROGRESS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_grade(user_key: str, lesson_id: str) -> int | None:
    users = _load_all().get("users", {})
    entry = users.get(user_key, {})
    val = entry.get(lesson_id)
    return int(val) if val is not None else None


def get_user_grades(user_key: str) -> dict[str, int]:
    users = _load_all().get("users", {})
    raw = users.get(user_key, {})
    return {k: int(v) for k, v in raw.items()}


def save_grade(user_key: str, lesson_id: str, grade: int) -> None:
    if not lesson_id or grade < 2:
        return
    data = _load_all()
    users = data.setdefault("users", {})
    entry = users.setdefault(user_key, {})
    prev = entry.get(lesson_id)
    if prev is None or grade > int(prev):
        entry[lesson_id] = grade
        _save_all(data)


def save_session_grade(user_key: str, lesson_id: str, grade: int) -> None:
    save_grade(user_key, lesson_id, grade)
