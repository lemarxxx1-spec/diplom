from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS_DIR = ROOT / "data" / "tasks"


@dataclass
class TaskOption:
    symbol: str
    label: str


@dataclass
class AnalogyTask:
    id: int
    type: str
    instruction: str
    grid: list[list[str]]
    options: list[TaskOption]
    correct: str
    time_limit_sec: int = 60


def load_analogy_preschool() -> list[AnalogyTask]:
    path = TASKS_DIR / "analogy_preschool.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    tasks = []
    for item in raw:
        tasks.append(
            AnalogyTask(
                id=item["id"],
                type=item["type"],
                instruction=item["instruction"],
                grid=item["grid"],
                options=[TaskOption(**o) for o in item["options"]],
                correct=item["correct"],
                time_limit_sec=item.get("time_limit_sec", 60),
            )
        )
    return tasks


def tasks_for_session(task_types: list[str], count: int = 3) -> list[AnalogyTask]:
    """Return tasks matching selected types (preschool)."""
    result: list[AnalogyTask] = []
    if not task_types or "Аналогия" in task_types:
        result.extend(load_analogy_preschool())
    return result[:count]
