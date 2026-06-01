"""Shared helpers for exporting SIRS Logic_DB lessons to app JSON/assets."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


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
    dest.write_bytes(bytes(row[0]))
    return True


def export_question(
    cur,
    qid: int,
    task_num: int,
    asset_prefix: str,
    audio_prefix: str,
) -> dict[str, Any] | None:
    cur.execute(
        "SELECT nazvanie, condition_photo_id FROM questions WHERE id = %s",
        (qid,),
    )
    row = cur.fetchone()
    if not row or not row[1]:
        return None
    instruction, cond_id = row

    task_dir = f"{asset_prefix}/tasks"
    opt_dir = f"{asset_prefix}/options"
    cond_rel = f"{task_dir}/task{task_num:02d}.jpg"
    cond_path = ROOT / "assets" / cond_rel
    if not save_multim(cur, cond_id, cond_path):
        return None

    cur.execute(
        """
        SELECT id, nazvanie, righted, answerpicture_id
        FROM answers
        WHERE question_id = %s
        ORDER BY id
        """,
        (qid,),
    )
    options: list[dict[str, str]] = []
    correct_ids: list[str] = []
    for aid, label, righted, pic_id in cur.fetchall():
        if not pic_id:
            continue
        opt_id = str(aid)
        opt_rel = f"{opt_dir}/t{task_num}_opt_{aid}.jpg"
        if not save_multim(cur, pic_id, ROOT / "assets" / opt_rel):
            continue
        options.append({"id": opt_id, "image": opt_rel, "label": str(label).strip()})
        if righted:
            correct_ids.append(opt_id)

    if not options:
        return None

    multiple = len(correct_ids) > 1
    task: dict[str, Any] = {
        "id": task_num,
        "instruction": (instruction or "").strip(),
        "instruction_audio": f"{audio_prefix}/q_{qid}_instruction.wav",
        "image": cond_rel,
        "empty_cell": [0, 0],
        "options": options,
        "multiple": multiple,
    }
    if multiple:
        task["correct"] = correct_ids
    else:
        task["correct"] = correct_ids[0] if correct_ids else options[0]["id"]
    return task


def write_lesson_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
