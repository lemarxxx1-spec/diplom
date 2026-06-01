from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAVED_PATH = ROOT / "data" / "self_work_saved_params.json"


def has_saved_params() -> bool:
    if not SAVED_PATH.exists():
        return False
    try:
        data = json.loads(SAVED_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    return bool(data.get("task_types") or data.get("complexities"))


def load_saved_params() -> dict:
    if not SAVED_PATH.exists():
        return {"task_types": [], "complexities": []}
    try:
        data = json.loads(SAVED_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"task_types": [], "complexities": []}
    return {
        "task_types": list(data.get("task_types") or []),
        "complexities": list(data.get("complexities") or []),
    }


def save_params(task_types: list[str], complexities: list[str]) -> None:
    SAVED_PATH.parent.mkdir(parents=True, exist_ok=True)
    SAVED_PATH.write_text(
        json.dumps(
            {"task_types": task_types, "complexities": complexities},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
