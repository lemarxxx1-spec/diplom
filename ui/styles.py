from pathlib import Path

from ui.constants import APP_TITLE


def load_stylesheet() -> str:
    path = Path(__file__).resolve().parents[1] / "assets" / "theme" / "golden.qss"
    return path.read_text(encoding="utf-8")


def window_title(suffix: str) -> str:
    return f"{APP_TITLE} ({suffix})"
