# -*- coding: utf-8 -*-
from pathlib import Path
import re

b = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe").read_bytes()
t = b.decode("utf-16-le", errors="ignore")
for pat in [
    r"Показать[\w\s,\.;:\-«»()\"\'%/–—!?]{0,60}решени[\w\s,\.;:\-«»()\"\'%/–—!?]{0,40}",
    r"[\w\s,\.;:\-«»()\"\'%/–—!?]{0,30}решение\?[\w\s,\.;:\-«»()\"\'%/–—!?]{0,60}",
    r"мига[\w\s,\.;:\-«»()\"\'%/–—!?]{0,80}",
]:
    hits = sorted(set(re.findall(pat, t, re.UNICODE)))
    print("===", pat[:40])
    for h in hits[:20]:
        print(re.sub(r"\s+", " ", h).strip())
