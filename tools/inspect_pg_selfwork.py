import psycopg2
import sys

sys.stdout.reconfigure(encoding="utf-8")
SELF_TRAJECT_ID = 413
conn = psycopg2.connect(
    host="localhost", dbname="Logic_DB", user="postgres", password="postgres"
)
cur = conn.cursor()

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
    (SELF_TRAJECT_ID,),
)
print("lessons in self-work traject:")
for r in cur.fetchall():
    print(r)

cur.execute(
    """
    SELECT qt.nazvanie, cx.nazvanie, COUNT(*)
    FROM traject_lessons tl
    JOIN lessonsquestions lq ON lq.lesson_id = tl.lessons_id
    JOIN questions q ON q.id = lq.question_id
    JOIN questiontypes qt ON qt.id = q.question_type_id
    JOIN complexity cx ON cx.id = q.complexity_id
    WHERE tl.traject_id = %s
    GROUP BY qt.nazvanie, cx.nazvanie
    ORDER BY 1, 2
    """,
    (SELF_TRAJECT_ID,),
)
print("\ncounts by type/complexity:")
for r in cur.fetchall():
    print(r)

cur.execute(
    """
    SELECT q.id, LEFT(q.nazvanie, 80), qt.nazvanie, q.condition_photo_id
    FROM traject_lessons tl
    JOIN lessonsquestions lq ON lq.lesson_id = tl.lessons_id
    JOIN questions q ON q.id = lq.question_id
    JOIN questiontypes qt ON qt.id = q.question_type_id
    WHERE tl.traject_id = %s AND q.condition_photo_id IS NOT NULL
    ORDER BY q.id
    LIMIT 10
    """,
    (SELF_TRAJECT_ID,),
)
print("\nimage questions sample:")
for r in cur.fetchall():
    print(r)
    cur.execute(
        "SELECT id, nazvanie, righted, answerpicture_id FROM answers WHERE question_id=%s ORDER BY id",
        (r[0],),
    )
    for a in cur.fetchall():
        print("  ", a)

conn.close()
