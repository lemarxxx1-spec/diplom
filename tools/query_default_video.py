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
    print("=== DefaultVideo rows ===")
    print(run(
        "SELECT id, path_file, type, ext_file, octet_length(ba_file) AS sz "
        "FROM multim "
        "WHERE path_file ILIKE '%DefaultVideo%' "
        "ORDER BY path_file;"
    ))
    print("=== Video rows grade folders ===")
    print(run(
        "SELECT id, path_file, octet_length(ba_file) AS sz "
        "FROM multim "
        "WHERE path_file ~ 'DefaultVideo\\\\[2-5]\\\\' "
        "ORDER BY path_file;"
    ))


if __name__ == "__main__":
    main()
