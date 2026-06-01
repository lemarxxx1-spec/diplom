"""Export SIRS Logic_DB data to JSON for Python clone."""
import json
import subprocess
import sys
from pathlib import Path

PSQL = r"C:\Program Files\PostgreSQL\9.5\bin\psql.exe"
DB = "Logic_DB"
OUT = Path(__file__).resolve().parents[1] / "data" / "sirs_export"


def run_sql(sql: str) -> list[list[str]]:
    r = subprocess.run(
        [PSQL, "-U", "postgres", "-d", DB, "-A", "-F", "\t", "-c", sql],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr or r.stdout)
    lines = [ln for ln in r.stdout.strip().splitlines() if ln and not ln.startswith("(")]
    if len(lines) <= 1:
        return []
    rows = [ln.split("\t") for ln in lines[1:]]
    return rows


def export_table(name: str, sql: str) -> None:
    rows = run_sql(sql)
    path = OUT / f"{name}.json"
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{name}: {len(rows)} rows -> {path}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)

    export_table("users", "SELECT id, user_family, user_login, age, status, active FROM users;")
    export_table("questiontypes", "SELECT id, nazvanie FROM questiontypes ORDER BY id;")
    export_table("complexity", "SELECT id, nazvanie, question_level FROM complexity ORDER BY id;")
    export_table(
        "help",
        "SELECT id, title, LEFT(description, 500) FROM help ORDER BY id;",
    )
    export_table(
        "questions_sample",
        "SELECT id, nazvanie, question_type_id, complexity_id FROM questions ORDER BY id LIMIT 50;",
    )

    # views
    for view in ("show_users", "show_questions", "show_question_type", "show_complexity"):
        try:
            export_table(view, f"SELECT * FROM {view} LIMIT 100;")
        except Exception as exc:
            print(f"skip {view}: {exc}")

    meta = {
        "database": "Logic_DB",
        "preschool_user": {"login": "Ф", "password": "1", "age": 3, "status": "Preschooler"},
        "worktype_note": "PostgreSQL schema differs from Access DB.mdb",
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("done")


if __name__ == "__main__":
    main()
