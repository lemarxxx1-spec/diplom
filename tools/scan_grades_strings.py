# -*- coding: utf-8 -*-
from pathlib import Path
import re

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "grades_strings.txt"
b = EXE.read_bytes()
t = b.decode("utf-16-le", errors="ignore")
keywords = [
    "Мои оценки",
    "оценки",
    "Отчеты и диаграммы",
    "Персональные",
    "Групповые",
    "Олимпиадная подготовка",
    "Самостоятельная работа",
    "Диагностика",
    "Тип результатов",
    "Диаграмма",
    "Выберите отчет",
    "Журнал попыток",
    "Обучение",
]
found = []
for kw in keywords:
    for m in re.finditer(re.escape(kw) + r"[\w\s,\.;:\-«»()\"\'%/–—!?]{0,120}", t, re.UNICODE):
        s = re.sub(r"\s+", " ", m.group()).strip()
        if len(s) >= len(kw):
            found.append(s)
uniq = list(dict.fromkeys(found))
OUT.write_text("\n".join(uniq), encoding="utf-8")
print(len(uniq), "->", OUT)
