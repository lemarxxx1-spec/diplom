"""Export first DefaultVideo per grade and middle frame."""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import psycopg2

OUT = Path(__file__).resolve().parent.parent / "assets" / "grades" / "animals"
OUT.mkdir(parents=True, exist_ok=True)


def export_frame(cur, row_id: int, name: str) -> None:
    cur.execute("SELECT ba_file FROM multim WHERE id = %s", (row_id,))
    row = cur.fetchone()
    if not row:
        print(name, "missing")
        return
    avi = OUT / f"{name}.avi"
    avi.write_bytes(bytes(row[0]))
    cap = cv2.VideoCapture(str(avi))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    mid = max(0, total // 2)
    cap.set(cv2.CAP_PROP_POS_FRAMES, mid)
    ok, frame = cap.read()
    if not ok:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ok, frame = cap.read()
    cap.release()
    if ok and frame is not None:
        cv2.imwrite(str(OUT / f"{name}.png"), frame)
        print(name, "frames", total, "saved", frame.shape)
    else:
        print(name, "no frame")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = psycopg2.connect(dbname="Logic_DB", user="postgres", host="localhost")
    cur = conn.cursor()
    cur.execute(
        "SELECT id, path_file FROM multim "
        "WHERE path_file ILIKE '%DefaultVideo%2%1.avi' "
        "OR path_file ILIKE '%DefaultVideo%3%1.avi' "
        "OR path_file ILIKE '%DefaultVideo%4%1.avi' "
        "OR path_file ILIKE '%Video%5%1.avi' "
        "ORDER BY id"
    )
    for row_id, path in cur.fetchall():
        grade = path.replace("\\", "/").split("/")[-2]
        export_frame(cur, row_id, f"grade_{grade}_1")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
