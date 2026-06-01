"""Query SIRS Logic_DB PostgreSQL database."""
import subprocess
import sys

PSQL = r"C:\Program Files\PostgreSQL\9.5\bin\psql.exe"
DB = "Logic_DB"


def run_sql(sql: str) -> str:
    r = subprocess.run(
        [PSQL, "-U", "postgres", "-d", DB, "-c", sql],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = r.stdout + r.stderr
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(run_sql(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema='public' ORDER BY 1;"
    ))

    # find user tables
    for sql in [
        "SELECT * FROM users LIMIT 10;",
        "SELECT * FROM Users LIMIT 10;",
        "SELECT * FROM \"Users\" LIMIT 10;",
    ]:
        print(f"\n--- {sql} ---")
        out = run_sql(sql)
        if "does not exist" not in out and "ERROR" not in out:
            print(out)
            break
        print(out[:300])


if __name__ == "__main__":
    main()
