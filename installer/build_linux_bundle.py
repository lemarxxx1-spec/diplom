"""Устаревший архив с исходниками (apt/pip на целевой машине).

Для пользователей используйте build_linux_run.py → SIRS-Logic-Setup-*-linux-amd64.run
"""
from __future__ import annotations

import shutil
import tarfile
import tempfile
from pathlib import Path

INSTALLER_DIR = Path(__file__).resolve().parent
ROOT = INSTALLER_DIR.parent
VERSION = (INSTALLER_DIR / "version.txt").read_text(encoding="utf-8").strip()
OUT_DIR = ROOT / "dist" / "installer"
PKG_NAME = f"sirs-logic-{VERSION}-linux-src"

INCLUDE = (
    "main.py",
    "app_paths.py",
    "requirements.txt",
    "settings.json",
    "assets",
    "data",
    "screens",
    "services",
    "tasks",
    "ui",
)

EXCLUDE_DIRS = {"__pycache__", ".git", "build", "dist", "installer", "tools", "docs", ".venv", "venv"}
EXCLUDE_SUFFIX = {".pyc", ".pyo", ".wav.profile"}


def _should_skip(path: Path) -> bool:
    if any(part in EXCLUDE_DIRS for part in path.parts):
        return True
    return path.suffix.lower() in EXCLUDE_SUFFIX


def build_linux_source_tarball() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"{PKG_NAME}.tar.gz"

    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / PKG_NAME
        staging.mkdir()

        for name in INCLUDE:
            src = ROOT / name
            dst = staging / name
            if src.is_dir():
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.wav.profile"))
            elif src.is_file():
                shutil.copy2(src, dst)

        shutil.copy2(INSTALLER_DIR / "linux" / "install.sh", staging / "install.sh")
        shutil.copy2(INSTALLER_DIR / "linux" / "uninstall.sh", staging / "uninstall.sh")
        shutil.copy2(INSTALLER_DIR / "linux" / "sirs-logic.desktop", staging / "sirs-logic.desktop")
        linux_readme = INSTALLER_DIR / "УСТАНОВКА_LINUX.txt"
        if linux_readme.exists():
            shutil.copy2(linux_readme, staging / "УСТАНОВКА_LINUX.txt")
            shutil.copy2(linux_readme, staging / "README.txt")
        if (INSTALLER_DIR / "assets" / "app.png").exists():
            shutil.copy2(INSTALLER_DIR / "assets" / "app.png", staging / "app.png")

        with tarfile.open(out_path, "w:gz") as tar:
            tar.add(staging, arcname=PKG_NAME)

    print(f"Linux: {out_path}")
    return out_path


if __name__ == "__main__":
    build_linux_source_tarball()
