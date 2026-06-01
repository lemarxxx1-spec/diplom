"""Export grade animal videos from Logic_DB and extract preview frames."""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import psycopg2

OUT = Path(__file__).resolve().parent.parent / "assets" / "grades" / "animals"
OUT.mkdir(parents=True, exist_ok=True)

GRADE_IDS = {
    2: 5,
    3: 9,
    4: 17,
    5: 25,
}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = psycopg2.connect(dbname="Logic_DB", user="postgres", host="localhost")
    cur = conn.cursor()
    for grade, row_id in GRADE_IDS.items():
        cur.execute("SELECT ba_file, path_file FROM multim WHERE id = %s", (row_id,))
        row = cur.fetchone()
        if not row:
            print(f"grade {grade}: row {row_id} missing")
            continue
        blob, path_file = row
        avi = OUT / f"grade_{grade}.avi"
        avi.write_bytes(bytes(blob))
        print(f"grade {grade}: {avi.name} from {path_file} ({len(blob)} bytes)")

        cap = cv2.VideoCapture(str(avi))
        ok, frame = cap.read()
        cap.release()
        if not ok or frame is None:
            print(f"grade {grade}: no frame")
            continue
        png = OUT / f"grade_{grade}.png"
        cv2.imwrite(str(png), frame)
        print(f"grade {grade}: saved frame {png.name} {frame.shape}")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
