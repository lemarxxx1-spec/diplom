"""Пути приложения: режим разработки и собранный установщик (PyInstaller)."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

APP_ID = "sirs-aso-logic"
APP_NAME = "СИРС развитие логического мышления"

_WRITABLE_DATA_FILES = (
    "users.json",
    "teacher.json",
    "lesson_progress.json",
    "task_type_progress.json",
    "self_work_saved_params.json",
    "self_work_history.json",
    "olympiad_attempts.json",
)


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def bundle_root() -> Path:
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent


def user_root() -> Path:
    if not is_frozen():
        return bundle_root()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / APP_ID
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_path() -> Path:
    return user_root() / "settings.json"


def data_read_dir() -> Path:
    return bundle_root() / "data"


def data_write_path(name: str) -> Path:
    path = user_root() / "data" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def assets_dir() -> Path:
    return bundle_root() / "assets"


def ensure_user_data() -> None:
    if not is_frozen():
        return

    bundle = bundle_root()
    target = user_root()

    src_settings = bundle / "settings.json"
    dst_settings = target / "settings.json"
    if src_settings.exists() and not dst_settings.exists():
        shutil.copy2(src_settings, dst_settings)

    for name in _WRITABLE_DATA_FILES:
        src = bundle / "data" / name
        dst = target / "data" / name
        if src.exists() and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


