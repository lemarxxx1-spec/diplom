"""Проверка Linux tar.gz на Windows (структура архива)."""
from __future__ import annotations

import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARBALL = ROOT / "dist" / "installer" / "sirs-logic-1.0.0-linux-src.tar.gz"

REQUIRED = (
    "main.py",
    "app_paths.py",
    "requirements.txt",
    "settings.json",
    "install.sh",
    "uninstall.sh",
    "sirs-logic.desktop",
    "assets/theme/golden.qss",
    "data/levels.json",
    "screens/main_menu.py",
    "services/settings.py",
    "tasks/option_utils.py",
    "ui/constants.py",
)


def main() -> int:
    if not TARBALL.is_file():
        print(f"FAIL: не найден {TARBALL}")
        return 1

    with tarfile.open(TARBALL, "r:gz") as tar:
        names = tar.getnames()
        top = names[0].split("/")[0] if names else ""
        if not top:
            print("FAIL: пустой архив")
            return 1

        missing = []
        for rel in REQUIRED:
            path = f"{top}/{rel}".replace("\\", "/")
            if path not in names:
                missing.append(rel)

        if missing:
            print("FAIL: отсутствуют файлы:")
            for m in missing:
                print(f"  - {m}")
            return 1

        install = tar.extractfile(f"{top}/install.sh")
        if install is None:
            print("FAIL: install.sh не читается")
            return 1
        body = install.read().decode("utf-8", errors="replace")
        for needle in ("/opt/sirs-logic", "sirs-logic", "python3 -m venv"):
            if needle not in body:
                print(f"FAIL: install.sh не содержит '{needle}'")
                return 1

    print(f"OK: {TARBALL.name}")
    print(f"OK: корневая папка {top}")
    print(f"OK: {len(REQUIRED)} обязательных файлов на месте")
    print("OK: install.sh содержит нужные команды")
    print("")
    print("Полный тест install.sh + PyQt6 нужен на Linux (Astra/WSL).")
    print("  sudo bash installer/linux/test_install.sh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
