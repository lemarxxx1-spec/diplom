"""Inspect SIRS DB.mdb for preschool self-work (WorkType=0) questions."""
from __future__ import annotations

import sys

import pyodbc

MDB = r"E:\SIRS 5.1 - Logic\sirs\AdditionalPrograms\db\DB.mdb"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = pyodbc.connect(
        r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=" + MDB + ";"
    )
    cur = conn.cursor()

    print("=== Question types ===")
    cur.execute("SELECT Id, Nazvanie FROM QuestionTypes ORDER BY Id")
    types = {r[0]: r[1] for r in cur.fetchall()}
    for tid, name in types.items():
        print(tid, name)

    print("\n=== Complexity levels ===")
    cur.execute("SELECT Id, Nazvanie, Question_Level FROM CompleXity ORDER BY Question_Level, Id")
    complexities = cur.fetchall()
    for r in complexities:
        print(r)

    print("\n=== Self-work (WorkType=0) counts by type ===")
    cur.execute(
        """
        SELECT qt.Nazvanie, COUNT(*)
        FROM (Questions AS q
        INNER JOIN QuestionTypes AS qt ON q.QuestionType_Id = qt.Id)
        WHERE q.WorkType = 0
        GROUP BY qt.Nazvanie
        """
    )
    for r in cur.fetchall():
        print(r)

    print("\n=== Self-work with condition photo ===")
    cur.execute(
        """
        SELECT TOP 10 q.Id, q.Nazvanie, q.QuestionType_Id, q.ConditionPhoto_Id, q.CompleXity_Id
        FROM Questions AS q
        WHERE q.WorkType = 0 AND q.ConditionPhoto_Id IS NOT NULL
        ORDER BY q.Id
        """
    )
    rows = cur.fetchall()
    for row in rows:
        tname = types.get(row[2], str(row[2]))
        print("Q", row[0], tname, "photo", row[3], "cx", row[4])
        print("  text:", (row[1] or "")[:80])
        cur.execute(
            "SELECT Id, Nazvanie, Righted, Picture FROM Answers WHERE Question_Id=? ORDER BY Id",
            row[0],
        )
        for a in cur.fetchall():
            pic = a[3]
            plen = len(pic) if pic else 0
            print(f"    ans {a[0]}: {a[1]!r} right={a[2]} pic_bytes={plen}")


if __name__ == "__main__":
    main()
