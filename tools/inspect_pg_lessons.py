import psycopg2
import sys

sys.stdout.reconfigure(encoding="utf-8")
conn = psycopg2.connect(
    host="localhost", dbname="Logic_DB", user="postgres", password="postgres"
)
cur = conn.cursor()

for tid in (410, 411, 414, 415, 416, 417, 418):
    cur.execute("SELECT nazvanie FROM traject WHERE id=%s", (tid,))
    row = cur.fetchone()
    if not row:
        continue
    print(f"\n=== {tid}: {row[0]} ===")
    cur.execute(
        """
        SELECT l.id, l.nazvanie, COUNT(lq.question_id)
        FROM traject_lessons tl
        JOIN lessons l ON l.id = tl.lessons_id
        LEFT JOIN lessonsquestions lq ON lq.lesson_id = l.id
        WHERE tl.traject_id = %s
        GROUP BY l.id, l.nazvanie
        ORDER BY l.id
        """,
        (tid,),
    )
    for r in cur.fetchall():
        print(f"  lesson {r[0]}: {r[1][:70]} tasks={r[2]}")

conn.close()
