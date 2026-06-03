from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / "settings.json"

DEFAULTS = {
    "font_size": 20,
    "font_family": "Segoe UI",
    "bg_color": "#FFFFFF",
    "text_color": "#000000",
    "theme": "Golden (internal)",
    "tasks_in_self_work": 3,
    "smileys_on_error": False,
    "show_component_numbers": True,
    "results_table_mode": "marked",
    "highlight_scores": True,
    "remember_params": True,
    "round_grades": False,
    "olympiad_blink": True,
    "applause": True,
    "admin_password": "123",
}


def load_settings() -> dict:
    if SETTINGS_PATH.exists():
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        merged = deepcopy(DEFAULTS)
        merged.update(data)
        return merged
    return deepcopy(DEFAULTS)


def save_settings(data: dict) -> None:
    SETTINGS_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def change_admin_password(current: str, new_password: str) -> tuple[bool, str]:
    current = current.strip()
    new_password = new_password.strip()
    if not new_password:
        return False, "Введите новый пароль."
    settings = load_settings()
    if settings.get("admin_password", DEFAULTS["admin_password"]) != current:
        return False, "Неверный текущий пароль администратора."
    settings["admin_password"] = new_password
    save_settings(settings)
    return True, ""
