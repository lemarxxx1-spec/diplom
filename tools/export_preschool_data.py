"""Export preschool data from Logic_DB."""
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
    return r.stdout + (r.stderr if r.stderr else "")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    queries = {
        "users": "SELECT id, user_family, user_login, age, status, active FROM users;",
        "groups": "SELECT * FROM groups;",
        "questiontypes": "SELECT * FROM questiontypes ORDER BY id;",
        "complexity": "SELECT * FROM complexity ORDER BY id;",
        "questions_columns": """
            SELECT column_name FROM information_schema.columns
            WHERE table_name='questions' ORDER BY 1;
        """,
        "questions_preschool_diag": """
            SELECT q.id, qt.nazvanie AS type, q.nazvanie, q.worktype, c.nazvanie AS complexity
            FROM questions q
            LEFT JOIN questiontypes qt ON q.question_type_id = qt.id
            LEFT JOIN complexity c ON q.complexity_id = c.id
            WHERE q.worktype = 2
            ORDER BY q.id
            LIMIT 15;
        """,
        "questions_count": """
            SELECT qt.nazvanie, q.worktype, COUNT(*)
            FROM questions q
            JOIN questiontypes qt ON q.question_type_id = qt.id
            GROUP BY qt.nazvanie, q.worktype
            ORDER BY qt.nazvanie, q.worktype;
        """,
        "help_columns": """
            SELECT column_name FROM information_schema.columns
            WHERE table_name='help' ORDER BY 1;
        """,
        "help_concepts": "SELECT * FROM help LIMIT 5;",
        "help_count": "SELECT COUNT(*) FROM help;",
    }

    for name, sql in queries.items():
        print(f"\n{'='*60}\n{name}\n{'='*60}")
        print(run_sql(sql))


if __name__ == "__main__":
    main()
