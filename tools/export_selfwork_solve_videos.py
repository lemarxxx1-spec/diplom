# -*- coding: utf-8 -*-
"""Export solve videos for self-work questions from Logic_DB."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "data" / "tasks" / "self_work" / "questions.json"
OUT = ROOT / "assets" / "videos" / "self_work"
SELF_TRAJECT_ID = 413


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if not INDEX.exists():
        print("missing", INDEX)
        return

    pool = json.loads(INDEX.read_text(encoding="utf-8"))
    ids = {int(item["sirs_id"]) for item in pool if item.get("sirs_id")}
    conn = psycopg2.connect(
        host="localhost", dbname="Logic_DB", user="postgres", password="postgres"
    )
    cur = conn.cursor()
    OUT.mkdir(parents=True, exist_ok=True)
    updated = 0
    exported = 0

    for item in pool:
        sirs_id = int(item.get("sirs_id") or 0)
        if not sirs_id:
            continue
        cur.execute(
            "SELECT solve_video_id FROM questions WHERE id = %s",
            (sirs_id,),
        )
        row = cur.fetchone()
        if not row or not row[0]:
            continue
        cur.execute(
            "SELECT ba_file, ext_file FROM multim WHERE id = %s",
            (row[0],),
        )
        blob = cur.fetchone()
        if not blob or not blob[0]:
            continue
        ext = (blob[1] or ".mp4").lower()
        if ext not in {".mp4", ".avi", ".wmv", ".mkv"}:
            ext = ".mp4"
        rel = f"videos/self_work/{sirs_id}{ext}"
        dest = ROOT / "assets" / rel
        if not dest.exists() or dest.stat().st_size != len(blob[0]):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blob[0])
            exported += 1
        item["solve_video"] = rel
        updated += 1

    INDEX.write_text(
        json.dumps(pool, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"updated {updated} tasks, exported {exported} new videos -> {OUT}")
    conn.close()


if __name__ == "__main__":
    main()
