"""Полная сборка установщиков Windows (.exe) и Linux (.run)."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

INSTALLER_DIR = Path(__file__).resolve().parent
ROOT = INSTALLER_DIR.parent


def clean_artifacts() -> None:
    print("==> Очистка артефактов сборки...")
    build = ROOT / "build"
    if build.exists():
        shutil.rmtree(build, ignore_errors=True)

    dist = ROOT / "dist"
    if dist.exists():
        for item in dist.iterdir():
            if item.name == "installer":
                continue
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink(missing_ok=True)

    installer_dir = dist / "installer"
    if installer_dir.exists():
        for old in installer_dir.glob("SIRS-ASO-Logic-*"):
            old.unlink(missing_ok=True)
        for old in installer_dir.glob("sirs-logic-*-linux-src.tar.gz"):
            old.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Сборка установщиков SIRS-Logic")
    parser.add_argument("--skip-clean", action="store_true")
    parser.add_argument("--windows-only", action="store_true")
    parser.add_argument("--linux-only", action="store_true")
    args = parser.parse_args()

    if not args.skip_clean:
        clean_artifacts()

    if not args.linux_only:
        from build_installer import build_setup_exe

        win = build_setup_exe(skip_app=False)
        print(f"Windows: {win}")

    if not args.windows_only:
        from build_linux_run import build_linux_run

        try:
            linux = build_linux_run()
            print(f"Linux: {linux}")
        except SystemExit as exc:
            print(str(exc))
            return 1

    print("")
    print("Для пользователей:")
    print("  Windows: dist/installer/SIRS-Logic-Setup-*-win64.exe")
    print("  Linux:   dist/installer/SIRS-Logic-Setup-*-linux-amd64.run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
