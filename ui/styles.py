from pathlib import Path

from ui.constants import APP_TITLE


def load_stylesheet() -> str:
    root = Path(__file__).resolve().parents[1]
    path = root / "assets" / "theme" / "golden.qss"
    css = path.read_text(encoding="utf-8")
    arrow = (root / "assets" / "images" / "combo_arrow.png").as_posix()
    return css.replace("@COMBO_ARROW@", arrow)


def window_title(suffix: str) -> str:
    return f"{APP_TITLE} ({suffix})"
