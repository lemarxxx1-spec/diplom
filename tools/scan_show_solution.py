# -*- coding: utf-8 -*-
from pathlib import Path
import re

t = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe").read_bytes().decode("utf-16-le", errors="ignore")
for m in re.finditer(r".{0,25}Показать.{0,80}", t):
    s = re.sub(r"\s+", " ", m.group()).strip()
    if "реш" in s.lower() or "видео" in s.lower():
        print(s)
