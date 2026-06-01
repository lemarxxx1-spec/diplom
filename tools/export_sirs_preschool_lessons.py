"""Export all preschool olympiad, training and diag lessons from SIRS Logic_DB."""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.sirs_export_core import export_question, write_lesson_json  # noqa: E402

# app_lesson_id -> (mode folder, sirs lesson id, json filename, category title)
@dataclass(frozen=True)
class LessonMap:
    mode: str
    app_id: str
    sirs_lesson_id: int
    json_file: str
    category: str
    prefix_id: str


LESSONS: list[LessonMap] = [
    # Олимпиадная подготовка — 1–3 признака в образах
    LessonMap("olympiad", "1_1", 894, "lesson_1_1.json", "1. 1 признак в образах", "olympiad_1_1"),
    LessonMap("olympiad", "1_5", 898, "lesson_1_5.json", "1. 1 признак в образах", "olympiad_1_5"),
    LessonMap("olympiad", "1_6", 899, "lesson_1_6.json", "1. 1 признак в образах", "olympiad_1_6"),
    LessonMap("olympiad", "1_7", 900, "lesson_1_7.json", "1. 1 признак в образах", "olympiad_1_7"),
    LessonMap("olympiad", "1_8", 901, "lesson_1_8.json", "1. 1 признак в образах", "olympiad_1_8"),
    LessonMap("olympiad", "2_1_1", 905, "lesson_2_1_1.json", "2. 2 признака в образах", "olympiad_2_1_1"),
    LessonMap("olympiad", "2_1_2", 906, "lesson_2_1_2.json", "2. 2 признака в образах", "olympiad_2_1_2"),
    LessonMap("olympiad", "2_1_3", 909, "lesson_2_1_3.json", "2. 2 признака в образах", "olympiad_2_1_3"),
    LessonMap("olympiad", "3_1_1", 902, "lesson_3_1_1.json", "3. 3 признака в образах", "olympiad_3_1_1"),
    LessonMap("olympiad", "3_1_2", 907, "lesson_3_1_2.json", "3. 3 признака в образах", "olympiad_3_1_2"),
    LessonMap("olympiad", "3_1_3", 908, "lesson_3_1_3.json", "3. 3 признака в образах", "olympiad_3_1_3"),
    # Обучение (дошкольники)
    LessonMap("training", "4_1", 633, "lesson_4_1.json", "4. Обучение (Дошкольники)", "training_4_1"),
    LessonMap("training", "4_2", 624, "lesson_4_2.json", "4. Обучение (Дошкольники)", "training_4_2"),
    LessonMap("training", "4_3", 625, "lesson_4_3.json", "4. Обучение (Дошкольники)", "training_4_3"),
    LessonMap("training", "4_4", 636, "lesson_4_4.json", "4. Обучение (Дошкольники)", "training_4_4"),
    LessonMap("training", "4_5", 628, "lesson_4_5.json", "4. Обучение (Дошкольники)", "training_4_5"),
    LessonMap("training", "4_6", 627, "lesson_4_6.json", "4. Обучение (Дошкольники)", "training_4_6"),
    LessonMap("training", "4_7", 629, "lesson_4_7.json", "4. Обучение (Дошкольники)", "training_4_7"),
    LessonMap("training", "4_8", 632, "lesson_4_8.json", "4. Обучение (Дошкольники)", "training_4_8"),
    LessonMap("training", "4_9", 634, "lesson_4_9.json", "4. Обучение (Дошкольники)", "training_4_9"),
    LessonMap("training", "4_10", 635, "lesson_4_10.json", "4. Обучение (Дошкольники)", "training_4_10"),
    LessonMap("training", "4_11", 631, "lesson_4_11.json", "4. Обучение (Дошкольники)", "training_4_11"),
    # Диагностика (дошкольники)
    LessonMap("diag", "5_1", 637, "lesson_5_1.json", "5. Диагностика (Дошкольники)", "diag_5_1"),
    LessonMap("diag", "5_2", 638, "lesson_5_2.json", "5. Диагностика (Дошкольники)", "diag_5_2"),
    LessonMap("diag", "5_3", 639, "lesson_5_3.json", "5. Диагностика (Дошкольники)", "diag_5_3"),
    LessonMap("diag", "5_4", 640, "lesson_5_4.json", "5. Диагностика (Дошкольники)", "diag_5_4"),
    LessonMap("diag", "5_5", 641, "lesson_5_5.json", "5. Диагностика (Дошкольники)", "diag_5_5"),
    LessonMap("diag", "5_6", 642, "lesson_5_6.json", "5. Диагностика (Дошкольники)", "diag_5_6"),
    LessonMap("diag", "5_7", 643, "lesson_5_7.json", "5. Диагностика (Дошкольники)", "diag_5_7"),
    LessonMap("diag", "5_8", 644, "lesson_5_8.json", "5. Диагностика (Дошкольники)", "diag_5_8"),
]


def export_lesson(cur, spec: LessonMap) -> int:
    cur.execute("SELECT nazvanie FROM lessons WHERE id = %s", (spec.sirs_lesson_id,))
    row = cur.fetchone()
    if not row:
        print(f"skip {spec.app_id}: lesson {spec.sirs_lesson_id} not found")
        return 0
    title = row[0].strip()

    cur.execute(
        """
        SELECT question_id
        FROM lessonsquestions
        WHERE lesson_id = %s
        ORDER BY id
        """,
        (spec.sirs_lesson_id,),
    )
    qids = [r[0] for r in cur.fetchall()]

    asset_prefix = f"tasks/{spec.mode}/{spec.app_id}"
    audio_prefix = f"audio/{spec.mode}"
    tasks = []
    for num, qid in enumerate(qids, start=1):
        task = export_question(cur, qid, num, asset_prefix, audio_prefix)
        if task:
            tasks.append(task)

    instruction = tasks[0]["instruction"] if tasks else title
    payload = {
        "id": spec.prefix_id,
        "title": title,
        "category": spec.category,
        "level": 0,
        "instruction": instruction,
        "instruction_audio": f"{audio_prefix}/lesson_{spec.app_id}_instruction.wav",
        "tasks": tasks,
    }

    out_path = ROOT / "data" / "tasks" / spec.mode / spec.json_file
    write_lesson_json(out_path, payload)
    print(f"{spec.mode}/{spec.app_id}: {len(tasks)} tasks -> {out_path.name}")
    return len(tasks)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--password", default="postgres")
    args = parser.parse_args()

    try:
        conn = psycopg2.connect(
            host="localhost",
            dbname="Logic_DB",
            user="postgres",
            password=args.password,
        )
    except psycopg2.OperationalError as exc:
        print("Cannot connect to Logic_DB. Start SIRS LogicServer.")
        print(exc)
        sys.exit(1)

    cur = conn.cursor()
    total = 0
    for spec in LESSONS:
        total += export_lesson(cur, spec)
    conn.close()
    print(f"\nDone: {len(LESSONS)} lessons, {total} tasks exported.")


if __name__ == "__main__":
    main()
