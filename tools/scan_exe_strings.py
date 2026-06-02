# -*- coding: utf-8 -*-
from pathlib import Path
import re

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "exe_long_strings.txt"

def main():
    b = EXE.read_bytes()
    t = b.decode("utf-16-le", errors="ignore")
    found = []
    for m in re.finditer(r"[А-Яа-яЁё][А-Яа-яЁё0-9\s,\.;:\-«»()\"\'%/–—]{25,400}", t):
        s = re.sub(r"\s+", " ", m.group()).strip()
        low = s.lower()
        if any(k in low for k in (
            "олимпиад", "самостоятельн", "диагностик", "подготовк",
            "траектор", "урок", "мышлен", "режим",
        )):
            found.append(s)
    # also single-byte cp1251 long strings
    for m in re.finditer(rb"[\xc0-\xff][\x80-\xff\x20-\x7f]{20,400}", b):
        try:
            s = m.group().decode("cp1251")
            low = s.lower()
            if any(k in low for k in ("олимпиад", "самостоятельн", "диагностик")):
                found.append("[cp1251] " + s)
        except Exception:
            pass
    uniq = list(dict.fromkeys(found))
    OUT.write_text("\n".join(f"{i+1}. {s}" for i, s in enumerate(uniq)), encoding="utf-8")
    print(len(uniq), "->", OUT)

if __name__ == "__main__":
    main()
