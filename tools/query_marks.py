"""Query Logic_DB for mark/animal related tables."""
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
    tables = run(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema='public' ORDER BY 1;"
    )
    print(tables)
    for name in [
        "showresultsclassmark",
        "showresultsdiagmark",
        "showresultsindmark",
        "showresultsindmarkl",
        "tableavgmarks",
    ]:
        print("\n===", name, "===")
        print(run(f'SELECT * FROM "{name}" LIMIT 20;'))


if __name__ == "__main__":
    main()
