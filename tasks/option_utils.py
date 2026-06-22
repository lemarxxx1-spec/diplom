"""Фильтрация пустых вариантов ответа (белые плейсхолдеры)."""
from __future__ import annotations

from pathlib import Path

from app_paths import assets_dir


def _image_whiteness(image_rel: str) -> float | None:
    if not image_rel.strip():
        return None
    try:
        from PyQt6.QtGui import QImage, QPixmap
    except ImportError:
        return None

    path = assets_dir() / image_rel.replace("\\", "/")
    if not path.is_file():
        return None
    pm = QPixmap(str(path))
    if pm.isNull():
        return None
    img = pm.toImage().convertToFormat(QImage.Format.Format_Grayscale8)
    w, h = img.width(), img.height()
    if w <= 0 or h <= 0:
        return 1.0
    xs = range(0, w, max(1, w // 32))
    ys = range(0, h, max(1, h // 32))
    white = sum(1 for y in ys for x in xs if img.pixelColor(x, y).red() > 240)
    return white / (len(xs) * len(ys))


def is_empty_choice_option(option: dict, *, correct_ids: set[str]) -> bool:
    """Пустой вариант: белая картинка и не является правильным ответом."""
    opt_id = str(option.get("id", ""))
    if opt_id and opt_id in correct_ids:
        return False
    image_rel = str(option.get("image", "")).strip()
    if not image_rel:
        return False
    whiteness = _image_whiteness(image_rel)
    return whiteness is not None and whiteness >= 0.99


def filter_task_options(task: dict) -> dict:
    correct = task.get("correct")
    correct_ids = {
        str(x) for x in (correct if isinstance(correct, list) else [correct] if correct else [])
    }
    options = task.get("options") or []
    filtered = [o for o in options if not is_empty_choice_option(o, correct_ids=correct_ids)]
    if len(filtered) == len(options):
        return task
    updated = dict(task)
    updated["options"] = filtered
    return updated


def filter_options_list(
    options: list[dict],
    correct: str | list[str] | None,
) -> list[dict]:
    correct_ids = {
        str(x) for x in (correct if isinstance(correct, list) else [correct] if correct else [])
    }
    return [o for o in options if not is_empty_choice_option(o, correct_ids=correct_ids)]
