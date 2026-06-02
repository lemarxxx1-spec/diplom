# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from pathlib import Path

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "dfm_hints.txt"


def main() -> None:
    data = EXE.read_bytes()
    lines: list[str] = []
    t = data.decode("latin-1", errors="ignore")
    for m in re.finditer(r"Hint\s*=\s*'([^']{15,800})'", t):
        s = m.group(1).replace("#13#10", "\n").replace("\r\n", "\n")
        if any(k in s.lower() for k in ("олимп", "самост", "диагн", "режим", "подготов")):
            lines.append(s)
    t16 = data.decode("utf-16-le", errors="ignore")
    for title in ("Олимпиадная подготовка", "Самостоятельная работа", "Диагностика"):
        pos = 0
        while True:
            i = t16.find(title, pos)
            if i < 0:
                break
            chunk = t16[i + len(title) : i + len(title) + 800]
            chunk = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]+", "\n", chunk)
            chunk = re.sub(r"\n{3,}", "\n\n", chunk).strip()
            if len(chunk) > 20 and any(c.isalpha() for c in chunk[:80]):
                lines.append(f"=== after {title} ===\n{chunk[:500]}")
            pos = i + len(title)
    OUT.write_text("\n\n".join(lines), encoding="utf-8")
    print("lines", len(lines), "->", OUT)


if __name__ == "__main__":
    main()
