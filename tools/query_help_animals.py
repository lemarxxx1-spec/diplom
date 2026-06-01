import psycopg2
import sys

sys.stdout.reconfigure(encoding="utf-8")
conn = psycopg2.connect(dbname="Logic_DB", user="postgres", host="localhost")
cur = conn.cursor()
for term in ["живот", "обез", "дельф", "кит", "собак", "мартыш", "олимп", "оценк"]:
    cur.execute(
        "SELECT id, name FROM help WHERE name ILIKE %s OR description ILIKE %s LIMIT 5",
        (f"%{term}%", f"%{term}%"),
    )
    rows = cur.fetchall()
    if rows:
        print("===", term, "===")
        for r in rows:
            print(r)
cur.close()
conn.close()
