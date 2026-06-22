from app_paths import assets_dir
from ui.constants import APP_TITLE


def load_stylesheet() -> str:
    root = assets_dir()
    path = root / "theme" / "golden.qss"
    css = path.read_text(encoding="utf-8")
    images = root / "images"
    replacements = {
        "@COMBO_ARROW@": (images / "combo_arrow.png").as_posix(),
    }
    for key, value in replacements.items():
        css = css.replace(key, value)
    return css


def window_title(suffix: str) -> str:
    return f"{APP_TITLE} ({suffix})"
