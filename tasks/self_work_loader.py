from __future__ import annotations

import json
from app_paths import bundle_root

from services.self_work_history import pick_unseen
from tasks.olympiad_loader import ImageMatrixTask, ImageOption, OlympiadLesson
from tasks.option_utils import filter_options_list

SELF_WORK_DATA = bundle_root() / "data" / "tasks" / "self_work" / "questions.json"

COMPLEXITY_UI_TO_SIRS = {
    "Самые простые (1)": "Самые простые",
    "Простые (2)": "Простые",
    "Сложные (3)": "Сложные",
}


def _load_pool() -> list[dict]:
    if not SELF_WORK_DATA.exists():
        return []
    return json.loads(SELF_WORK_DATA.read_text(encoding="utf-8"))


def pool_available() -> bool:
    return SELF_WORK_DATA.exists() and len(_load_pool()) > 0


def pool_count() -> int:
    return len(_load_pool())


def count_matching(task_types: list[str], complexities: list[str]) -> int:
    pool = _load_pool()
    sirs_complex = {
        COMPLEXITY_UI_TO_SIRS.get(name, name) for name in (complexities or [])
    }
    selected_types = set(task_types or [])
    return sum(
        1
        for item in pool
        if (not selected_types or item["type"] in selected_types)
        and (not sirs_complex or item["complexity"] in sirs_complex)
    )


def build_self_work_lesson(
    task_types: list[str],
    complexities: list[str],
    count: int,
    user_name: str = "",
) -> OlympiadLesson:
    pool = _load_pool()
    sirs_complex = {
        COMPLEXITY_UI_TO_SIRS.get(name, name) for name in (complexities or [])
    }
    selected_types = set(task_types or [])

    filtered = [
        item
        for item in pool
        if (not selected_types or item["type"] in selected_types)
        and (not sirs_complex or item["complexity"] in sirs_complex)
    ]
    picked = pick_unseen(user_name, filtered, count)

    tasks: list[ImageMatrixTask] = []
    for idx, item in enumerate(picked, start=1):
        raw_correct = item["correct"]
        correct_ids = raw_correct if isinstance(raw_correct, list) else None
        correct = (
            raw_correct[0]
            if isinstance(raw_correct, list) and raw_correct
            else str(raw_correct)
        )
        options_raw = filter_options_list(item["options"], raw_correct)
        tasks.append(
            ImageMatrixTask(
                id=idx,
                image=item["image"],
                empty_cell=item.get("empty_cell", [0, 0]),
                correct=correct,
                options=[ImageOption(**o) for o in options_raw],
                instruction=item.get("instruction", ""),
                instruction_audio=item.get("instruction_audio", ""),
                multiple=bool(item.get("multiple")),
                correct_ids=correct_ids,
                task_type=item.get("type", ""),
                complexity=item.get("complexity", "Самые простые"),
                sirs_id=int(item.get("sirs_id") or 0),
                solve_video=str(item.get("solve_video") or ""),
            )
        )

    type_label = ", ".join(
        f"{i + 1}. {name}" for i, name in enumerate(task_types)
    ) if task_types else "Смешанные"
    return OlympiadLesson(
        id="self_work",
        title="Самостоятельная работа",
        category=type_label,
        level=0,
        instruction="",
        instruction_audio="",
        tasks=tasks,
    )
