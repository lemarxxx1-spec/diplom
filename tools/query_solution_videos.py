# -*- coding: utf-8 -*-
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

try:
    import psycopg2
except ImportError:
    print("no psycopg2")
    raise SystemExit(1)

conn = psycopg2.connect(
    host="localhost", dbname="Logic_DB", user="postgres", password="postgres"
)
cur = conn.cursor()
cur.execute(
    """
    SELECT column_name
    FROM information_schema.columns
    WHERE table_name = 'questions'
    ORDER BY ordinal_position
    """
)
cols = [r[0] for r in cur.fetchall()]
print("questions cols:", cols)
video_cols = [c for c in cols if "video" in c.lower() or "solution" in c.lower()]
print("video-ish:", video_cols)

for col in video_cols:
    cur.execute(
        f"SELECT id, {col} FROM questions WHERE {col} IS NOT NULL LIMIT 5"
    )
    print(col, "sample:", cur.fetchall())

cur.execute(
    """
    SELECT q.id, q.solution_video_id, m.path_file, m.ext_file
    FROM questions q
    JOIN multim m ON m.id = q.solution_video_id
    WHERE q.solution_video_id IS NOT NULL
    LIMIT 10
    """
)
print("solution paths:")
for row in cur.fetchall():
    print(row)

conn.close()
