"""Export preschool self-work questions from SIRS Logic_DB (traject 413)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
OUT_DATA = ROOT / "data" / "tasks" / "self_work"
OUT_ASSETS = ROOT / "assets" / "tasks" / "self_work"
SELF_TRAJECT_ID = 413

COMPLEXITY_MAP = {
    "Самые простые (1)": "Самые простые",
    "Простые (2)": "Простые",
    "Сложные (3)": "Сложные",
}


def save_multim(cur, multim_id: int, dest: Path) -> bool:
    cur.execute(
        "SELECT ba_file, ext_file FROM multim WHERE id = %s",
        (multim_id,),
    )
    row = cur.fetchone()
    if not row or not row[0]:
        return False
    ext = (row[1] or ".jpg").lower()
    if ext not in {".jpg", ".jpeg", ".png", ".bmp", ".gif"}:
        ext = ".jpg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(row[0])
    return True


def export(password: str) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    OUT_ASSETS.mkdir(parents=True, exist_ok=True)

    conn = psycopg2.connect(
        host="localhost",
        dbname="Logic_DB",
        user="postgres",
        password=password,
    )
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            q.id,
            q.nazvanie,
            qt.nazvanie,
            cx.nazvanie,
            q.condition_photo_id
        FROM traject_lessons tl
        JOIN lessonsquestions lq ON lq.lesson_id = tl.lessons_id
        JOIN questions q ON q.id = lq.question_id
        JOIN questiontypes qt ON qt.id = q.question_type_id
        JOIN complexity cx ON cx.id = q.complexity_id
        WHERE tl.traject_id = %s
          AND q.condition_photo_id IS NOT NULL
        ORDER BY q.id
        """,
        (SELF_TRAJECT_ID,),
    )
    questions = cur.fetchall()
    exported: list[dict] = []

    for qid, instruction, qtype, complexity, cond_id in questions:
        folder = OUT_ASSETS / str(qid)
        cond_path = folder / "condition.jpg"
        if not save_multim(cur, cond_id, cond_path):
            print(f"skip {qid}: no condition image")
            continue

        cur.execute(
            """
            SELECT id, nazvanie, righted, answerpicture_id
            FROM answers
            WHERE question_id = %s
            ORDER BY id
            """,
            (qid,),
        )
        answers = cur.fetchall()
        options = []
        correct_ids: list[str] = []
        for aid, label, righted, pic_id in answers:
            if not pic_id:
                continue
            opt_path = folder / f"opt_{aid}.jpg"
            if not save_multim(cur, pic_id, opt_path):
                continue
            opt_id = str(aid)
            rel = f"tasks/self_work/{qid}/opt_{aid}.jpg"
            options.append({"id": opt_id, "image": rel, "label": str(label).strip()})
            if righted:
                correct_ids.append(opt_id)

        if not options:
            print(f"skip {qid}: no answer images")
            continue

        multiple = len(correct_ids) > 1
        task = {
            "sirs_id": qid,
            "type": qtype,
            "complexity": complexity,
            "instruction": (instruction or "").strip(),
            "instruction_audio": f"audio/self_work/q_{qid}_instruction.wav",
            "image": f"tasks/self_work/{qid}/condition.jpg",
            "empty_cell": [0, 0],
            "options": options,
            "multiple": multiple,
        }
        if multiple:
            task["correct"] = correct_ids
        else:
            task["correct"] = correct_ids[0] if correct_ids else options[0]["id"]

        exported.append(task)
        print(f"exported {qid} ({qtype}, {complexity}) opts={len(options)}")

    index_path = OUT_DATA / "questions.json"
    index_path.write_text(
        json.dumps(exported, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nDone: {len(exported)} tasks -> {index_path}")
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--password", default="postgres")
    args = parser.parse_args()
    try:
        export(args.password)
    except psycopg2.OperationalError as exc:
        print("Cannot connect to Logic_DB. Start SIRS LogicServer and check password.")
        print(exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
