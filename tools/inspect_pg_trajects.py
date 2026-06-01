import psycopg2
import sys

sys.stdout.reconfigure(encoding="utf-8")
conn = psycopg2.connect(
    host="localhost", dbname="Logic_DB", user="postgres", password="postgres"
)
cur = conn.cursor()
cur.execute(
    'SELECT id, "WorkType", zoya_level, nazvanie FROM traject WHERE zoya_level = 0 ORDER BY id'
)
print("=== Preschool trajects (zoya_level=0) ===")
for r in cur.fetchall():
    print(r)

for tid in (410, 411, 413, 414, 415, 416, 417, 418):
    cur.execute(
        """
        SELECT COUNT(DISTINCT q.id)
        FROM traject_lessons tl
        JOIN lessonsquestions lq ON lq.lesson_id = tl.lessons_id
        JOIN questions q ON q.id = lq.question_id
        WHERE tl.traject_id = %s AND q.condition_photo_id IS NOT NULL
        """,
        (tid,),
    )
    cur.execute("SELECT nazvanie FROM traject WHERE id=%s", (tid,))
    name = cur.fetchone()
    print(f"traject {tid} {name}: {cur.fetchone()[0]} image questions")

conn.close()
