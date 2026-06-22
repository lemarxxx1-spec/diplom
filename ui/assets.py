from __future__ import annotations

from app_paths import assets_dir

ASSETS = assets_dir()
IMAGES = ASSETS / "images"


def asset_path(relative: str) -> Path:
    return ASSETS / relative.replace("\\", "/")


def image_path(name: str) -> Path:
    return IMAGES / name
