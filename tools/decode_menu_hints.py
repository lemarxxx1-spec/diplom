# -*- coding: utf-8 -*-
"""Decode UTF-16 chunks after main menu captions in Logic.exe."""
from __future__ import annotations

import re
import zlib
from pathlib import Path

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "decoded_hints.txt"


def try_zlib(raw: bytes) -> str | None:
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS, zlib.MAX_WBITS | 16):
        try:
            return zlib.decompress(raw, wbits).decode("utf-8", errors="replace")
        except Exception:
            pass
    return None


def extract_utf16_runs(data: bytes, offset: int, limit: int = 1200) -> list[str]:
    """Pull UTF-16LE runs from binary blob."""
    chunk = data[offset : offset + limit]
    runs: list[str] = []
    i = 0
    while i < len(chunk) - 1:
        chars: list[str] = []
        j = i
        while j < len(chunk) - 1:
            lo, hi = chunk[j], chunk[j + 1]
            if hi == 0 and 32 <= lo < 127:
                chars.append(chr(lo))
                j += 2
            elif hi == 0 and lo in (10, 13):
                chars.append("\n")
                j += 2
            elif hi != 0:
                code = lo | (hi << 8)
                if code in (10, 13):
                    chars.append("\n")
                elif 0x0400 <= code <= 0x04FF or code in (0x00AB, 0x00BB, 0x2013, 0x2014):
                    chars.append(chr(code))
                else:
                    break
                j += 2
            else:
                break
        if len(chars) >= 15:
            s = "".join(chars).strip()
            if re.search(r"[А-Яа-я]", s):
                runs.append(s)
            i = j
        else:
            i += 2
    return runs


def main() -> None:
    data = EXE.read_bytes()
    t16 = data.decode("utf-16-le", errors="ignore")
    lines: list[str] = []

    for title in (
        "Олимпиадная подготовка",
        "Самостоятельная работа",
        "Диагностика",
        "Мои оценки",
        "Выход",
    ):
        pos = 0
        n = 0
        while n < 5:
            i = t16.find(title, pos)
            if i < 0:
                break
            byte_off = i * 2
            lines.append(f"\n=== {title} utf16@{i} byte@{byte_off} ===")
            # context as utf16 runs in next bytes
            for run in extract_utf16_runs(data, byte_off + len(title.encode("utf-16-le"))):
                if len(run) > 20:
                    lines.append(run[:500])
            # try zlib on raw tail
            tail = data[byte_off : byte_off + 800]
            z = try_zlib(tail)
            if z and re.search(r"[А-Яа-я]", z):
                lines.append("ZLIB: " + z[:400])
            pos = i + len(title)
            n += 1

    # Search ShowHint / Hint in latin form
    t = data.decode("latin-1", errors="ignore")
    for m in re.finditer(r"ShowHint\s*=\s*True", t):
        start = max(0, m.start() - 2000)
        frag = t[start : m.start() + 500]
        for hm in re.finditer(r"Hint\s*=\s*'([^']{10,500})'", frag):
            s = hm.group(1).replace("#13#10", "\n")
            if re.search(r"[А-Яа-я]", s):
                lines.append("HINT: " + s)

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("Wrote", OUT, "lines", len(lines))


if __name__ == "__main__":
    main()
