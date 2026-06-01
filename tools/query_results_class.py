import subprocess
import sys

PSQL = r"C:\Program Files\PostgreSQL\9.5\bin\psql.exe"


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
    queries = [
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name='get_results_class' ORDER BY ordinal_position;",
        "SELECT * FROM get_results_class LIMIT 10;",
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name='results_class' ORDER BY ordinal_position;",
        "SELECT * FROM results_class LIMIT 5;",
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name='multim' ORDER BY ordinal_position;",
        "SELECT * FROM multim LIMIT 10;",
    ]
    for sql in queries:
        print("===", sql[:70], "===")
        print(run(sql))


if __name__ == "__main__":
    main()
