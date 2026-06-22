from __future__ import annotations

import json
from dataclasses import dataclass
from app_paths import bundle_root

_DATA = bundle_root() / "data" / "tasks"
DATA = _DATA / "olympiad"
TRAINING_DATA = _DATA / "training"
DIAG_DATA = _DATA / "diag"


@dataclass
class ImageOption:
    id: str
    image: str
    label: str


@dataclass
class ImageMatrixTask:
    id: int
    image: str
    empty_cell: list[int]
    correct: str
    options: list[ImageOption]
    instruction: str = ""
    instruction_audio: str = ""
    multiple: bool = False
    correct_ids: list[str] | None = None
    task_type: str = ""
    complexity: str = "Самые простые"
    sirs_id: int = 0
    solve_video: str = ""


@dataclass
class OlympiadLesson:
    id: str
    title: str
    category: str
    level: int
    instruction: str
    instruction_audio: str
    tasks: list[ImageMatrixTask]


LESSON_FILES = {
    "1_1": "lesson_1_1.json",
    "1_5": "lesson_1_5.json",
    "1_6": "lesson_1_6.json",
    "1_7": "lesson_1_7.json",
    "1_8": "lesson_1_8.json",
    "2_1_1": "lesson_2_1_1.json",
    "2_1_2": "lesson_2_1_2.json",
    "2_1_3": "lesson_2_1_3.json",
    "3_1_1": "lesson_3_1_1.json",
    "3_1_2": "lesson_3_1_2.json",
    "3_1_3": "lesson_3_1_3.json",
}

TRAINING_LESSON_FILES = {
    "4_1": "lesson_4_1.json",
    "4_2": "lesson_4_2.json",
    "4_3": "lesson_4_3.json",
    "4_4": "lesson_4_4.json",
    "4_5": "lesson_4_5.json",
    "4_6": "lesson_4_6.json",
    "4_7": "lesson_4_7.json",
    "4_8": "lesson_4_8.json",
    "4_9": "lesson_4_9.json",
    "4_10": "lesson_4_10.json",
    "4_11": "lesson_4_11.json",
}

DIAG_LESSON_FILES = {
    "5_1": "lesson_5_1.json",
    "5_2": "lesson_5_2.json",
    "5_3": "lesson_5_3.json",
    "5_4": "lesson_5_4.json",
    "5_5": "lesson_5_5.json",
    "5_6": "lesson_5_6.json",
    "5_7": "lesson_5_7.json",
    "5_8": "lesson_5_8.json",
}


from tasks.option_utils import filter_options_list


def _task_from_raw(t: dict) -> ImageMatrixTask:
    raw_correct = t["correct"]
    options_raw = filter_options_list(t["options"], raw_correct)
    return ImageMatrixTask(
        id=t["id"],
        image=t["image"],
        empty_cell=t["empty_cell"],
        correct=t["correct"] if isinstance(t["correct"], str) else "",
        options=[ImageOption(**o) for o in options_raw],
        instruction=t.get("instruction", ""),
        instruction_audio=t.get("instruction_audio", ""),
        multiple=bool(t.get("multiple")),
        correct_ids=(
            t["correct"]
            if isinstance(t["correct"], list)
            else ([t["correct"]] if t.get("multiple") else None)
        ),
    )


def load_lesson(lesson_id: str) -> OlympiadLesson:
    if lesson_id in TRAINING_LESSON_FILES:
        path = TRAINING_DATA / TRAINING_LESSON_FILES[lesson_id]
    elif lesson_id in DIAG_LESSON_FILES:
        path = DIAG_DATA / DIAG_LESSON_FILES[lesson_id]
    else:
        filename = LESSON_FILES.get(lesson_id, f"lesson_{lesson_id}.json")
        path = DATA / filename
    raw = json.loads(path.read_text(encoding="utf-8"))
    tasks = [_task_from_raw(t) for t in raw["tasks"]]
    return OlympiadLesson(
        id=raw["id"],
        title=raw["title"],
        category=raw["category"],
        level=raw["level"],
        instruction=raw["instruction"],
        instruction_audio=raw.get("instruction_audio", ""),
        tasks=tasks,
    )
