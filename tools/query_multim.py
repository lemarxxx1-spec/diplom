import subprocess
import sys
from pathlib import Path

PSQL = r"C:\Program Files\PostgreSQL\9.5\bin\psql.exe"
OUT = Path(__file__).resolve().parent / "_multim_export"


def run(sql: str) -> str:
    r = subprocess.run(
        [PSQL, "-U", "postgres", "-d", "Logic_DB", "-c", sql],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return r.stdout + r.stderr


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(run(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name='multim' ORDER BY ordinal_position;"
    ))
    print(run(
        "SELECT id, name, description, length(data) AS data_len "
        "FROM multim ORDER BY id LIMIT 30;"
    ))
    print(run(
        "SELECT id, name, description FROM multim "
        "WHERE name ILIKE '%mark%' OR name ILIKE '%class%' OR description ILIKE '%mark%' "
        "OR name ILIKE '%ulit%' OR name ILIKE '%zay%' OR description ILIKE '%жив%' "
        "ORDER BY id LIMIT 30;"
    ))


if __name__ == "__main__":
    main()
