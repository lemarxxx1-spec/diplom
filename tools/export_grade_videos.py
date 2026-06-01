"""Export DefaultVideo AVIs for grade 2-5 from PostgreSQL and grab preview frames."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PSQL = r"C:\Program Files\PostgreSQL\9.5\bin\psql.exe"
OUT = Path(__file__).resolve().parent.parent / "assets" / "grades" / "animals"
OUT.mkdir(parents=True, exist_ok=True)

# Smallest file per grade folder in DefaultVideo/Video
GRADE_IDS = {
    2: 5,   # DefaultVideo/2/5.avi
    3: 9,   # DefaultVideo/3/3.avi
    4: 17,  # Video/4/3.avi
    5: 25,  # Video/5/5.avi
}


def export_avi(row_id: int, grade: int) -> Path | None:
    avi = OUT / f"grade_{grade}.avi"
    sql = f"COPY (SELECT ba_file FROM multim WHERE id = {row_id}) TO STDOUT WITH (FORMAT binary)"
    r = subprocess.run(
        [PSQL, "-U", "postgres", "-d", "Logic_DB", "-c", sql],
        capture_output=True,
    )
    if not r.stdout or len(r.stdout) < 1000:
        print(f"grade {grade}: export failed", r.stderr.decode("utf-8", "ignore")[:200])
        return None
    avi.write_bytes(r.stdout)
    print(f"grade {grade}: saved {avi.name} ({len(r.stdout)} bytes)")
    return avi


def frame_with_ffmpeg(avi: Path, grade: int) -> None:
    png = OUT / f"grade_{grade}.png"
    r = subprocess.run(
        ["ffmpeg", "-y", "-i", str(avi), "-vframes", "1", str(png)],
        capture_output=True,
        text=True,
    )
    if r.returncode == 0 and png.exists():
        print(f"grade {grade}: frame {png.name}")
    else:
        print(f"grade {grade}: ffmpeg failed", r.stderr[:300] if r.stderr else "")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    for grade, row_id in GRADE_IDS.items():
        avi = export_avi(row_id, grade)
        if avi:
            frame_with_ffmpeg(avi, grade)


if __name__ == "__main__":
    main()
