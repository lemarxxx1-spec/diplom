from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
EXPORT = DATA / "sirs_export"


def load_json(name: str, fallback=None):
    path = DATA / name
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return fallback if fallback is not None else []


def load_help() -> list[tuple[str, str]]:
    path = EXPORT / "help.json"
    if not path.exists():
        return [("Аналогия", "Сходство предметов или явлений.")]
    rows = json.loads(path.read_text(encoding="utf-8"))
    result: list[tuple[str, str]] = []
    for row in rows:
        if len(row) >= 3 and str(row[0]).isdigit():
            title = str(row[1]).strip()
            desc = str(row[2]).strip()
            if title and desc and len(title) < 80:
                result.append((title, desc))
    return result[:48] if result else [("Аналогия", "Сходство предметов или явлений.")]
