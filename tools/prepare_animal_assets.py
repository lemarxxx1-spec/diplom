"""Prepare animal grade media from SIRS PostgreSQL (run once)."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import cv2
import psycopg2

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "grades" / "animals"

# DefaultVideo/{grade}/1.avi in Logic_DB.multim
PRIMARY_IDS = {
    2: 1,
    3: 7,
    4: 15,
    5: 21,
}


def export_grade(cur, grade: int, row_id: int) -> None:
    cur.execute("SELECT ba_file FROM multim WHERE id = %s", (row_id,))
    row = cur.fetchone()
    if not row:
        print(f"grade {grade}: missing row {row_id}")
        return
    blob = bytes(row[0])
    avi = OUT / f"grade_{grade}.avi"
    png = OUT / f"grade_{grade}.png"
    avi.write_bytes(blob)

    cap = cv2.VideoCapture(str(avi))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, total // 2))
    ok, frame = cap.read()
    if not ok:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ok, frame = cap.read()
    cap.release()
    if ok and frame is not None:
        cv2.imwrite(str(png), frame)
    print(f"grade {grade}: {avi.name} ({len(blob)} bytes), poster={png.exists()}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    conn = psycopg2.connect(dbname="Logic_DB", user="postgres", host="localhost")
    cur = conn.cursor()
    for grade, row_id in PRIMARY_IDS.items():
        export_grade(cur, grade, row_id)
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
