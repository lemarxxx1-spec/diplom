import psycopg2
import sys

sys.stdout.reconfigure(encoding="utf-8")
conn = psycopg2.connect(
    host="localhost", dbname="Logic_DB", user="postgres", password="postgres"
)
cur = conn.cursor()
cur.execute(
    'SELECT "WorkType", zoya_level, COUNT(*) FROM traject GROUP BY "WorkType", zoya_level ORDER BY 1, 2'
)
print("traject counts:")
for r in cur.fetchall():
    print(r)
cur.execute(
    'SELECT id, "WorkType", zoya_level, nazvanie FROM traject WHERE zoya_level=0 ORDER BY "WorkType", id LIMIT 20'
)
print("\npreschool trajects:")
for r in cur.fetchall():
    print(r)
conn.close()
