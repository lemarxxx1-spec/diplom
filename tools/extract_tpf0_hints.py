# -*- coding: utf-8 -*-
"""Extract Hint from embedded Delphi TPF0 forms in Logic.exe."""
from __future__ import annotations

import re
from pathlib import Path

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
OUT = Path(__file__).resolve().parents[1] / "docs" / "tpf0_hints.txt"


def decode_delphi_string(raw: bytes) -> str:
    # length-prefixed or null-terminated in latin-1 / cp1251
    for enc in ("cp1251", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            pass
    return raw.decode("latin-1", errors="replace")


def main() -> None:
    data = EXE.read_bytes()
    lines: list[str] = []
    marker = b"TPF0"
    pos = 0
    forms = 0
    while forms < 200:
        i = data.find(marker, pos)
        if i < 0:
            break
        # read up to 200k or next TPF0
        j = data.find(marker, i + 4)
        chunk = data[i : j if j > 0 else i + 200000]
        text = chunk.decode("latin-1", errors="ignore")
        if any(
            k in text
            for k in ("MainMenu", "OlympBtn", "SelfBtn", "frmMain", "TfrmMain")
        ):
            forms += 1
            lines.append(f"\n===== FORM @ {i} =====\n")
            # Hint strings in dfm binary often appear as Hint + string
            for m in re.finditer(
                r"(OlympBtn|SelfBtn|MenuOlymp|btnOlymp|btnSelf)[^\x00]{0,200}",
                text,
            ):
                lines.append("COMP: " + repr(m.group()[:180]))
            for m in re.finditer(r"Hint.{0,5}([\x20-\xff]{10,400})", text):
                s = m.group(1)
                s = re.sub(r"[\x00-\x08\x0e-\x1f]", " ", s).strip()
                if len(s) > 15:
                    lines.append("HINTRAW: " + s[:300])
        pos = i + 4
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("forms", forms, "->", OUT)


if __name__ == "__main__":
    main()
