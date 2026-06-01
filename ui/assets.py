from __future__ import annotations

from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
IMAGES = ASSETS / "images"


def asset_path(relative: str) -> Path:
    return ASSETS / relative.replace("\\", "/")


def image_path(name: str) -> Path:
    return IMAGES / name
