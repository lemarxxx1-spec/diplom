# -*- coding: utf-8 -*-
"""Find main-menu hint strings in SIRS Logic.exe or PostgreSQL."""
from __future__ import annotations

import re
import sys
from pathlib import Path

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "menu_hints_found.txt"


def from_exe() -> list[str]:
    if not EXE.exists():
        return [f"EXE not found: {EXE}"]
    t = EXE.read_bytes().decode("utf-16-le", errors="ignore")
    found: list[str] = []
    # Delphi hints often stored as Caption#13#10Hint or consecutive strings.
    patterns = [
        r"Олимпиадная подготовка\s*[\r\n]+\s*([^\r\n]{10,300})",
        r"Самостоятельная работа\s*[\r\n]+\s*([^\r\n]{10,300})",
        r"Диагностика\s*[\r\n]+\s*([^\r\n]{10,300})",
    ]
    for pat in patterns:
        for m in re.finditer(pat, t):
            found.append(m.group(0).strip())
    # Long strings mentioning modes.
    for m in re.finditer(
        r"[А-Яа-яЁё][А-Яа-яЁё0-9\s,\.;:\-«»()/]{40,280}", t
    ):
        s = re.sub(r"\s+", " ", m.group()).strip()
        low = s.lower()
        if (
            ("олимпиад" in low or "самостоятельн" in low)
            and ("режим" in low or "траектор" in low or "урок" in low or "задач" in low)
        ):
            found.append(s)
    return list(dict.fromkeys(found))


def from_pg() -> list[str]:
    try:
        import psycopg2
    except ImportError:
        return ["psycopg2 not installed"]
    rows: list[str] = []
    try:
        conn = psycopg2.connect(dbname="Logic_DB", user="postgres", host="localhost")
        cur = conn.cursor()
        cur.execute(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public' ORDER BY 1
            """
        )
        tables = [r[0] for r in cur.fetchall()]
        for table in tables:
            if not any(
                x in table.lower()
                for x in ("menu", "hint", "worktype", "work_type", "mode")
            ):
                continue
            cur.execute(
                """
                SELECT column_name FROM information_schema.columns
                WHERE table_name = %s
                """,
                (table,),
            )
            cols = [r[0] for r in cur.fetchall()]
            text_cols = [
                c
                for c in cols
                if any(
                    x in c.lower()
                    for x in ("hint", "tooltip", "descr", "comment", "name", "text")
                )
            ]
            if not text_cols:
                continue
            sel = ", ".join(text_cols[:6])
            cur.execute(f"SELECT {sel} FROM {table} LIMIT 50")
            for row in cur.fetchall():
                line = " | ".join(str(v) for v in row if v)
                if any(
                    k in line.lower()
                    for k in ("олимп", "самост", "диагн", "подготов")
                ):
                    rows.append(f"{table}: {line}")
        conn.close()
    except Exception as exc:
        rows.append(f"PG error: {exc}")
    return rows


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parts = ["=== EXE ===", *from_exe(), "", "=== PG ===", *from_pg()]
    OUT.write_text("\n".join(parts), encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
