"""Inspect SIRS Logic.exe and DB.mdb for UI strings and data."""
import re
import sys
from pathlib import Path

EXE = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")
MDB = Path(r"E:\SIRS 5.1 - Logic\sirs\AdditionalPrograms\db\DB.mdb")

KEYWORDS = [
    "уровень", "Диагност", "Самост", "Аналог", "Настрой", "Главное",
    "СИРС", "Дошколь", "Справка", "Отчет", "Сложност", "Далее", "Назад",
    "Классиф", "Сравнен", "Различ", "Родствен", "Признак", "Golden",
]


def extract_cp1251_strings(data: bytes, min_len: int = 6) -> set[str]:
    found: set[str] = set()
    i = 0
    while i < len(data):
        start = i
        buf = bytearray()
        while i < len(data) and (
            0x20 <= data[i] <= 0x7E or 0xC0 <= data[i] <= 0xFF
        ):
            buf.append(data[i])
            i += 1
        if len(buf) >= min_len:
            try:
                s = buf.decode("cp1251")
                if any(k.lower() in s.lower() for k in KEYWORDS):
                    found.add(s.strip())
            except UnicodeDecodeError:
                pass
        else:
            i += 1
    return found


def extract_utf16_strings(data: bytes, min_len: int = 4) -> set[str]:
    found: set[str] = set()
    i = 0
    while i < len(data) - 1:
        if data[i + 1] == 0 and 0x20 <= data[i] < 0x7F:
            j = i
            chars = []
            while j < len(data) - 1 and data[j + 1] == 0 and 0x20 <= data[j] < 0x7F:
                chars.append(chr(data[j]))
                j += 2
            if len(chars) >= min_len:
                s = "".join(chars)
                if any(k.lower() in s.lower() for k in KEYWORDS):
                    found.add(s)
            i = j
        else:
            i += 1
    return found


def read_mdb_strings(path: Path) -> set[str]:
    data = path.read_bytes()
    found: set[str] = set()
    for match in re.finditer(rb"[\xC0-\xFF][\x80-\xBF\xC0-\xFF\x20-\x7E]{2,80}", data):
        try:
            s = match.group().decode("cp1251").strip()
            if len(s) >= 4 and any("\u0400" <= c <= "\u04FF" for c in s):
                found.add(s)
        except UnicodeDecodeError:
            continue
    return found


def main() -> None:
    if EXE.exists():
        data = EXE.read_bytes()
        cp = extract_cp1251_strings(data)
        u16 = extract_utf16_strings(data)
        print("=== Logic.exe CP1251 strings (filtered) ===")
        for s in sorted(cp)[:100]:
            print(s)
        print(f"\n... total cp1251 matches: {len(cp)}")
        print("\n=== Logic.exe UTF-16 ASCII strings (filtered) ===")
        for s in sorted(u16)[:30]:
            print(s)

    if MDB.exists():
        mdb_strings = read_mdb_strings(MDB)
        keywords_in_mdb = sorted(
            s for s in mdb_strings if any(k.lower() in s.lower() for k in KEYWORDS)
        )
        print("\n=== DB.mdb strings (filtered) ===")
        for s in keywords_in_mdb[:80]:
            print(s)
        print(f"\n... total mdb keyword matches: {len(keywords_in_mdb)}")


if __name__ == "__main__":
    main()
