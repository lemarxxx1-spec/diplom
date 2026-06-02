from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HISTORY_PATH = ROOT / "data" / "self_work_history.json"

TYPE_ORDER = [
    "Аналогия",
    "Классификация",
    "Признаки в образах",
    "Различие",
    "Родственные связи",
    "Сравнение",
]
COMPLEXITY_ORDER = ["Самые простые", "Простые", "Сложные"]


def _load() -> dict:
    if not HISTORY_PATH.exists():
        return {"users": {}}
    try:
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"users": {}}


def _save(data: dict) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_seen_ids(user: str) -> set[int]:
    if not user:
        return set()
    entry = (_load().get("users", {}) or {}).get(user, {}) or {}
    return {int(x) for x in (entry.get("seen_sirs_ids") or [])}


def mark_seen(user: str, sirs_id: int) -> None:
    if not user or not sirs_id:
        return
    data = _load()
    users = data.setdefault("users", {})
    entry = users.setdefault(user, {"seen_sirs_ids": []})
    seen = entry.setdefault("seen_sirs_ids", [])
    sid = int(sirs_id)
    if sid not in seen:
        seen.append(sid)
    _save(data)


def sort_pool(items: list[dict]) -> list[dict]:
    def key(item: dict) -> tuple:
        t = item.get("type", "")
        c = item.get("complexity", "")
        return (
            TYPE_ORDER.index(t) if t in TYPE_ORDER else 99,
            COMPLEXITY_ORDER.index(c) if c in COMPLEXITY_ORDER else 99,
            int(item.get("sirs_id") or 0),
        )

    return sorted(items, key=key)


def pick_unseen(user: str, pool: list[dict], count: int) -> list[dict]:
    """Берёт следующие непоказанные задачи в стабильном порядке (без повторов)."""
    ordered = sort_pool(pool)
    if not ordered:
        return []

    seen = get_seen_ids(user)
    unseen = [item for item in ordered if int(item.get("sirs_id") or 0) not in seen]
    if not unseen:
        unseen = ordered
        data = _load()
        users = data.setdefault("users", {})
        entry = users.setdefault(user, {"seen_sirs_ids": []})
        pool_ids = {int(x.get("sirs_id") or 0) for x in ordered}
        entry["seen_sirs_ids"] = [
            sid for sid in entry.get("seen_sirs_ids", []) if sid not in pool_ids
        ]
        _save(data)

    if count <= 0 or count >= len(unseen):
        return unseen
    return unseen[:count]
