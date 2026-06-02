# -*- coding: utf-8 -*-
from pathlib import Path
import re

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "solution_strings.txt"
b = EXE.read_bytes()
t = b.decode("utf-16-le", errors="ignore")
keys = [
    "решени",
    "Показать",
    "показать",
    "мига",
    "видео",
    "Видео",
    "самостоят",
    "неверн",
    "правильн",
    "вариант",
]
found = []
for kw in keys:
    for m in re.finditer(re.escape(kw) + r"[\w\s,\.;:\-«»()\"\'%/–—!?]{0,120}", t, re.UNICODE):
        s = re.sub(r"\s+", " ", m.group()).strip()
        if len(s) >= len(kw):
            found.append(s)
OUT.write_text("\n".join(dict.fromkeys(found)), encoding="utf-8")
print(len(dict.fromkeys(found)), "->", OUT)
