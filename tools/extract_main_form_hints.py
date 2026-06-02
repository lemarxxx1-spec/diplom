# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from pathlib import Path

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "main_form_hints.txt"
FORM_OFFSET = 48292620


def extract_utf8_strings(blob: bytes, min_len: int = 8) -> list[str]:
    found: list[str] = []
    i = 0
    while i < len(blob) - min_len:
        if blob[i] < 0x80:
            i += 1
            continue
        j = i
        while j < len(blob):
            b = blob[j]
            if b < 0x80:
                if b in (9, 10, 13, 32) or 0x20 <= b < 0x7F:
                    j += 1
                    continue
                break
            if 0xC0 <= b <= 0xF4:
                j += 1
                if j < len(blob) and 0x80 <= blob[j] <= 0xBF:
                    j += 1
                    if j < len(blob) and 0x80 <= blob[j] <= 0xBF:
                        j += 1
                        if j < len(blob) and 0x80 <= blob[j] <= 0xBF:
                            j += 1
                    continue
                break
            break
        if j - i >= min_len:
            try:
                s = blob[i:j].decode("utf-8")
                if re.search(r"[А-Яа-я]", s):
                    found.append(s)
            except Exception:
                pass
        i = max(i + 1, j)
    return list(dict.fromkeys(found))


def main() -> None:
    data = EXE.read_bytes()
    chunk = data[FORM_OFFSET : FORM_OFFSET + 250000]
    strings = extract_utf8_strings(chunk)
    # also cp1251 runs after Hint marker
    text = chunk.decode("latin-1", errors="ignore")
    for m in re.finditer(r"Hint\x04(.{2,500})", text):
        raw = m.group(1)
        for enc in ("utf-8", "cp1251"):
            try:
                s = raw.encode("latin-1").decode(enc, errors="strict")
                if re.search(r"[А-Яа-я]", s):
                    strings.append(s.split("\x00")[0][:400])
            except Exception:
                pass

    lines = [f"{n}. {s}" for n, s in enumerate(dict.fromkeys(strings), 1)]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(len(lines), "->", OUT)


if __name__ == "__main__":
    main()
