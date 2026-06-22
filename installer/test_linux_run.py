"""Проверка структуры Linux .run установщика (без запуска на Linux)."""
from __future__ import annotations

import io
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTALLER = ROOT / "installer"
OUT = ROOT / "dist" / "installer"
MARKER = b"__ARCHIVE_BELOW__"
VERSION = (INSTALLER / "version.txt").read_text(encoding="utf-8").strip()
RUN = OUT / f"SIRS-Logic-Setup-{VERSION}-linux-amd64.run"


def test_stub() -> None:
    stub = (INSTALLER / "linux" / "makeself_stub.sh").read_text(encoding="utf-8")
    assert "__ARCHIVE_BELOW__" in stub
    assert "/opt/sirs-logic" in stub
    assert "uninstall.sh" in stub


def test_run_if_exists() -> None:
    if not RUN.is_file():
        print(f"SKIP: {RUN} не найден (соберите на Linux: python3 installer/build_linux_run.py)")
        return

    data = RUN.read_bytes()
    pos = data.find(MARKER)
    assert pos != -1, "нет метки __ARCHIVE_BELOW__"

    payload = io.BytesIO(data[pos + len(MARKER) + 1 :])
    with tarfile.open(fileobj=payload, mode="r:gz") as tar:
        names = tar.getnames()
    assert any(n.endswith("SIRS-Logic/SIRS-Logic") for n in names), names[:5]
    print(f"OK: {RUN.name} ({RUN.stat().st_size // 1024 // 1024} МБ)")


if __name__ == "__main__":
    test_stub()
    test_run_if_exists()
    print("Проверка пройдена.")
