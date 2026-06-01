import subprocess
import sys
from pathlib import Path

PSQL = r"C:\Program Files\PostgreSQL\9.5\bin\psql.exe"
OUT = Path(__file__).resolve().parent / "_multim_images"
OUT.mkdir(exist_ok=True)


def run(sql: str) -> str:
    r = subprocess.run(
        [PSQL, "-U", "postgres", "-d", "Logic_DB", "-c", sql],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return r.stdout + r.stderr


def export_blob(row_id: int, ext: str) -> None:
    ext = ext or "bin"
    out_file = OUT / f"{row_id}.{ext.lstrip('.')}"
    sql = (
        f"\\o {out_file}\n"
        f"SELECT encode(ba_file, 'base64') FROM multim WHERE id = {row_id};\n"
        f"\\o\n"
    )
    # use psql copy via python subprocess with -t -A
    r = subprocess.run(
        [PSQL, "-U", "postgres", "-d", "Logic_DB", "-t", "-A", "-c",
         f"SELECT encode(ba_file, 'escape') FROM multim WHERE id = {row_id};"],
        capture_output=True,
    )
    if r.stdout:
        out_file.write_bytes(r.stdout)
        print("saved bytes", out_file, len(r.stdout))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(run(
        "SELECT id, path_file, type, ext_file, octet_length(ba_file) AS sz "
        "FROM multim ORDER BY id LIMIT 50;"
    ))
    for pattern in ["mark", "Mark", "class", "Class", "ball", "Ball", "grade", "animal", "zver", "Result", "Child"]:
        print(f"\n=== path_file ILIKE '%{pattern}%' ===")
        print(run(
            f"SELECT id, path_file, type, ext_file, octet_length(ba_file) AS sz "
            f"FROM multim WHERE path_file ILIKE '%{pattern}%' ORDER BY id LIMIT 20;"
        ))


if __name__ == "__main__":
    main()
