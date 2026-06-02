# -*- coding: utf-8 -*-
from pathlib import Path
import re

b = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe").read_bytes()
start = 49460000
end = 49470000
chunk = b[start:end]

strings = []
i = 0
while i < len(chunk):
    if chunk[i] >= 0x80:
        j = i
        while j < len(chunk):
            try:
                chunk[i : j + 1].decode("utf-8")
                j += 1
            except UnicodeDecodeError:
                break
        if j - i >= 6:
            try:
                s = chunk[i:j].decode("utf-8")
                if re.search(r"[А-Яа-яЁё]", s) and len(s) >= 4:
                    strings.append((start + i, s))
            except Exception:
                pass
        i = j
    else:
        i += 1

out = Path(__file__).resolve().parents[1] / "docs" / "menu_utf8_hints_ordered.txt"
lines = [f"{off}: {s}" for off, s in strings]
out.write_text("\n".join(lines), encoding="utf-8")
print(len(lines), "strings")
