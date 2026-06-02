# -*- coding: utf-8 -*-
from pathlib import Path
import re

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
b = EXE.read_bytes()
t = b.decode("utf-16-le", errors="ignore")
keys = [
    "смайл",
    "ошиб",
    "неверн",
    "попроб",
    "ответ",
    "верно",
    "невер",
    "аплод",
    "самостоят",
]
found = set()
pat = re.compile(r"[А-Яа-яЁё][А-Яа-яЁё0-9\s,\.;:\-«»()\"\'%/–—!?]{8,200}")
for m in pat.finditer(t):
    s = re.sub(r"\s+", " ", m.group()).strip()
    low = s.lower()
    if any(k in low for k in keys):
        found.add(s)
for s in sorted(found, key=len):
    print(s)
print("--- count", len(found))
OUT = Path(__file__).resolve().parents[1] / "docs" / "error_strings.txt"
OUT.write_text("\n".join(sorted(found, key=len)), encoding="utf-8")
print("written", OUT)
