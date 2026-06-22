from __future__ import annotations

import math
from app_paths import assets_dir

from PyQt6.QtCore import Qt, QPoint, QPointF, QRectF, QSize
from PyQt6.QtGui import (
    QColor,
    QFont,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import QLabel

_ASSETS_IMAGES = assets_dir() / "images"
_MENU_ICON_DIR = _ASSETS_IMAGES / "menu"
ACTION_BTN_ICON = 52
VIDEO_CTRL_ICON = 44
SPEAKER_BTN_ICON = 72

# PNG из оригинала часто 1024×1024; обрезка прозрачности по всем пикселям без
# кэша занимала ~1–2 с на каждую кнопку при старте.
_CROP_MAX_DIM = 256
_cropped_by_path: dict[str, QPixmap] = {}
_tight_by_key: dict[tuple[str, int], QPixmap] = {}
_scaled_by_key: dict[tuple[str, int], QPixmap] = {}


def _pixmap(draw_fn, size: int = 32) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw_fn(p, size)
    p.end()
    return pm


def menu_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#008B8B"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, s - 1, s - 1)
        p.setPen(QPen(QColor("white"), 2))
        y = s // 2
        p.drawLine(s // 4, y - 5, 3 * s // 4, y - 5)
        p.drawLine(s // 4, y, 3 * s // 4, y)
        p.drawLine(s // 4, y + 5, 3 * s // 4, y + 5)

    return _pixmap(draw, size)


def help_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, s - 1, s - 1)
        p.setPen(QPen(QColor("white")))
        f = QFont("Tahoma", max(8, s // 2), QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(0, 0, s, s, int(Qt.AlignmentFlag.AlignCenter), "?")

    return _pixmap(draw, size)


def sirs_logo(size: int = 36) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setPen(QPen(QColor("#333"), 1))
        p.setBrush(QColor(255, 80, 80, 180))
        p.drawEllipse(2, 2, s - 8, s - 8)
        p.setBrush(QColor(80, 180, 80, 180))
        p.drawEllipse(s // 4, 2, s - 8, s - 8)
        p.setBrush(QColor(80, 80, 255, 180))
        p.drawEllipse(s // 3, s // 4, s - 8, s - 8)
        f = QFont("Tahoma", 7, QFont.Weight.Bold)
        p.setFont(f)
        p.setPen(QPen(QColor("black")))
        p.drawText(0, 0, s, s, int(Qt.AlignmentFlag.AlignCenter), "СИРС")

    return _pixmap(draw, size)


def check_icon(size: int = 40) -> QPixmap:
    loaded = _tight_scaled_png(_ASSETS_IMAGES / "start.png", size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#228B22"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setPen(QPen(QColor("white"), 3))
        p.drawLine(s // 5, s // 2, s // 2, 3 * s // 4)
        p.drawLine(s // 2, 3 * s // 4, 4 * s // 5, s // 4)

    return _pixmap(draw, size)


def next_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    """Зелёная стрелка для кнопок «Далее»."""
    path = _ASSETS_IMAGES / "next.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded
    return nav_arrow_icon("right", size)


def start_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    """Зелёная галочка для кнопок «Начать»."""
    return check_icon(size)


def _strip_dark_background(pm: QPixmap, *, threshold: int = 48) -> QPixmap:
    img = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    for y in range(img.height()):
        for x in range(img.width()):
            c = QColor(img.pixel(x, y))
            if c.alpha() > 0 and c.red() <= threshold and c.green() <= threshold and c.blue() <= threshold:
                c.setAlpha(0)
                img.setPixelColor(x, y, c)
    return QPixmap.fromImage(img)


def _strip_light_background(pm: QPixmap, *, threshold: int = 245) -> QPixmap:
    img = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    for y in range(img.height()):
        for x in range(img.width()):
            c = QColor(img.pixel(x, y))
            if c.alpha() > 0 and c.red() >= threshold and c.green() >= threshold and c.blue() >= threshold:
                c.setAlpha(0)
                img.setPixelColor(x, y, c)
    return QPixmap.fromImage(img)


def _icon_png(path: Path, size: int, *, strip_dark: bool = False, strip_light: bool = False) -> QPixmap | None:
    if not path.is_file():
        return None
    cache_key = (str(path.resolve()), size, strip_dark, strip_light)
    hit = _tight_by_key.get(cache_key)
    if hit is not None and not hit.isNull():
        return hit
    src = QPixmap(str(path))
    if src.isNull():
        return None
    if strip_dark:
        src = _strip_dark_background(src)
    if strip_light:
        src = _strip_light_background(src)
    cropped = _crop_transparent(src)
    scaled = cropped.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (scaled.width() - size) // 2)
    y = max(0, (scaled.height() - size) // 2)
    result = scaled.copy(x, y, min(size, scaled.width()), min(size, scaled.height()))
    if strip_light:
        result = _strip_light_background(result)
    _tight_by_key[cache_key] = result
    return result


def _draw_glossy_close(p: QPainter, s: int) -> None:
    margin = s * 0.2
    thickness = max(4, s // 5)
    grad = QLinearGradient(0, 0, s, s)
    grad.setColorAt(0.0, QColor("#FF7070"))
    grad.setColorAt(0.45, QColor("#E02020"))
    grad.setColorAt(1.0, QColor("#9B1010"))
    pen = QPen(QBrush(grad), thickness, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(int(margin), int(margin), int(s - margin), int(s - margin))
    p.drawLine(int(s - margin), int(margin), int(margin), int(s - margin))
    shine = QPen(QColor(255, 255, 255, 170), max(2, thickness // 3), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(shine)
    offset = max(1, thickness // 5)
    p.drawLine(int(margin + offset), int(margin + offset), int(s - margin + offset), int(s - margin + offset))
    p.drawLine(int(s - margin + offset), int(margin + offset), int(margin + offset), int(s - margin + offset))


def _crop_transparent(pm: QPixmap, *, alpha_min: int = 32) -> QPixmap:
    w, h = pm.width(), pm.height()
    if max(w, h) > _CROP_MAX_DIM:
        pm = pm.scaled(
            _CROP_MAX_DIM,
            _CROP_MAX_DIM,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
    img = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    w, h = img.width(), img.height()
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if QColor(img.pixel(x, y)).alpha() > alpha_min:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
    if max_x < min_x or max_y < min_y:
        return pm
    return pm.copy(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)


def _cropped_png_source(path: Path) -> QPixmap | None:
    if not path.is_file():
        return None
    key = str(path.resolve())
    cached = _cropped_by_path.get(key)
    if cached is not None and not cached.isNull():
        return cached
    src = QPixmap(str(path))
    if src.isNull():
        return None
    cropped = _crop_transparent(src)
    _cropped_by_path[key] = cropped
    return cropped


def _tight_scaled_png(path: Path, size: int) -> QPixmap | None:
    if not path.is_file():
        return None
    cache_key = (str(path.resolve()), size)
    hit = _tight_by_key.get(cache_key)
    if hit is not None and not hit.isNull():
        return hit
    cropped = _cropped_png_source(path)
    if cropped is None:
        return None
    scaled = cropped.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (scaled.width() - size) // 2)
    y = max(0, (scaled.height() - size) // 2)
    result = scaled.copy(x, y, min(size, scaled.width()), min(size, scaled.height()))
    _tight_by_key[cache_key] = result
    return result


def _scaled_png(path: Path, size: int) -> QPixmap | None:
    if not path.is_file():
        return None
    cache_key = (str(path.resolve()), size)
    hit = _scaled_by_key.get(cache_key)
    if hit is not None and not hit.isNull():
        return hit
    cropped = _cropped_png_source(path)
    if cropped is None:
        return None
    result = cropped.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    _scaled_by_key[cache_key] = result
    return result


def prewarm_common_icons() -> None:
    """Подгрузка частых PNG-кнопок (вызывать после QApplication)."""
    names = (
        "person_key.png",
        "footprints.png",
        "registration.png",
        "admin_gear.png",
        "power.png",
        "exit_door.png",
        "next.png",
        "start.png",
        "close.png",
        "back.png",
        "key.png",
        "report_sheet.png",
        "save_disk.png",
        "speaker.png",
    )
    for name in names:
        _tight_scaled_png(_ASSETS_IMAGES / name, ACTION_BTN_ICON)
    for name in (
        "video_play.png",
        "video_pause.png",
        "video_rewind_10.png",
        "video_forward_10.png",
    ):
        _tight_scaled_png(_ASSETS_IMAGES / name, VIDEO_CTRL_ICON)
    _tight_scaled_png(_ASSETS_IMAGES / "person_key.png", 48)


def door_back_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    """Дверь со стрелкой для кнопок «Назад» и «Выход»."""
    loaded = _icon_png(_ASSETS_IMAGES / "exit_door.png", size, strip_light=True)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#8B4513"))
        p.setPen(QPen(QColor("#333"), 1))
        door_x = s * 5 // 12
        door_y = s // 6
        door_w = s * 5 // 12
        door_h = s * 2 // 3
        p.drawRect(door_x, door_y, door_w, door_h)
        p.setBrush(QColor("#FFD700"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(door_x + door_w - s // 7, door_y + door_h // 2 - s // 14, s // 8, s // 8)
        p.setBrush(QColor("#0066CC"))
        arrow = QPolygonF(
            [
                QPointF(s // 5, s / 2),
                QPointF(door_x - s // 10, s / 2 - s // 7),
                QPointF(door_x - s // 10, s / 2 + s // 7),
            ]
        )
        p.drawPolygon(arrow)
        p.setPen(QPen(QColor("#0066CC"), max(2, s // 18)))
        p.drawLine(int(s // 5), int(s / 2), int(door_x), int(s / 2))

    return _pixmap(draw, size)


def exit_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    """Дверь со стрелкой — как кнопка «Назад» в самостоятельной работе."""
    return door_back_icon(size)


_VIDEO_PLAY_COLOR = QColor("#1B8A3E")
_VIDEO_GLYPH_COLOR = QColor("#2D3436")
_VIDEO_SKIP_COLOR = QColor("#3D4F5F")


def _draw_play_triangle(p: QPainter, s: int) -> None:
    path = QPainterPath()
    inset = s * 0.22
    path.moveTo(inset + s * 0.06, inset)
    path.lineTo(inset + s * 0.06, s - inset)
    path.lineTo(s - inset, s / 2)
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(_VIDEO_PLAY_COLOR)
    p.drawPath(path)


def _draw_pause_bars(p: QPainter, s: int) -> None:
    bar_w = max(4, s // 6)
    gap = max(5, s // 6)
    top = int(s * 0.24)
    h = int(s * 0.38)
    cx = s // 2
    radius = max(2, bar_w // 3)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(_VIDEO_GLYPH_COLOR)
    p.drawRoundedRect(cx - gap - bar_w, top, bar_w, h, radius, radius)
    p.drawRoundedRect(cx + gap, top, bar_w, h, radius, radius)


def _draw_skip_triangle(p: QPainter, cx: float, cy: float, size: float, *, forward: bool) -> None:
    half = size / 2
    if forward:
        pts = [
            QPointF(cx - half, cy - half),
            QPointF(cx - half, cy + half),
            QPointF(cx + half, cy),
        ]
    else:
        pts = [
            QPointF(cx + half, cy - half),
            QPointF(cx + half, cy + half),
            QPointF(cx - half, cy),
        ]
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(_VIDEO_SKIP_COLOR)
    p.drawPolygon(QPolygonF(pts))


def _draw_skip_10_glyph(p: QPainter, s: int, *, forward: bool) -> None:
    tri = s * 0.11
    bar_w = max(2, s // 16)
    y = s * 0.36
    mid = s / 2
    if forward:
        _draw_skip_triangle(p, mid - tri * 1.1, y, tri * 2, forward=True)
        _draw_skip_triangle(p, mid + tri * 0.35, y, tri * 2, forward=True)
        p.setBrush(_VIDEO_SKIP_COLOR)
        p.drawRoundedRect(int(mid + tri * 1.45), int(y - tri), bar_w, int(tri * 2), 1, 1)
    else:
        p.setBrush(_VIDEO_SKIP_COLOR)
        p.drawRoundedRect(int(mid - tri * 1.45 - bar_w), int(y - tri), bar_w, int(tri * 2), 1, 1)
        _draw_skip_triangle(p, mid - tri * 0.35, y, tri * 2, forward=False)
        _draw_skip_triangle(p, mid + tri * 1.1, y, tri * 2, forward=False)

    f = QFont("Segoe UI", max(8, s // 5), QFont.Weight.Bold)
    p.setFont(f)
    p.setPen(_VIDEO_SKIP_COLOR)
    p.drawText(0, int(s * 0.58), s, int(s * 0.34), int(Qt.AlignmentFlag.AlignCenter), "10")


def _video_ctrl_png(filename: str, fallback, size: int = VIDEO_CTRL_ICON) -> QPixmap:
    loaded = _tight_scaled_png(_ASSETS_IMAGES / filename, size)
    if loaded is not None:
        return loaded
    return fallback(size)


def play_icon(size: int = VIDEO_CTRL_ICON) -> QPixmap:
    return _video_ctrl_png("video_play.png", lambda s: _pixmap(_draw_play_triangle, s), size)


def pause_icon(size: int = VIDEO_CTRL_ICON) -> QPixmap:
    return _video_ctrl_png("video_pause.png", lambda s: _pixmap(_draw_pause_bars, s), size)


def rewind_10_icon(size: int = VIDEO_CTRL_ICON) -> QPixmap:
    return _video_ctrl_png(
        "video_rewind_10.png",
        lambda s: _pixmap(lambda p, sz: _draw_skip_10_glyph(p, sz, forward=False), s),
        size,
    )


def stop_icon(size: int = VIDEO_CTRL_ICON) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        side = int(s * 0.34)
        x = (s - side) // 2
        y = int(s * 0.24)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#C62828"))
        p.drawRoundedRect(x, y, side, side, max(2, s // 16), max(2, s // 16))

    return _pixmap(draw, size)


def forward_10_icon(size: int = VIDEO_CTRL_ICON) -> QPixmap:
    return _video_ctrl_png(
        "video_forward_10.png",
        lambda s: _pixmap(lambda p, sz: _draw_skip_10_glyph(p, sz, forward=True), s),
        size,
    )


def back_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    """Зелёная стрелка для кнопок «Назад»."""
    path = _ASSETS_IMAGES / "back.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded
    return nav_arrow_icon("left", size)


def forbid_icon(size: int = 40) -> QPixmap:
    loaded = _icon_png(_ASSETS_IMAGES / "close.png", size, strip_dark=True)
    if loaded is not None:
        return loaded
    return _pixmap(_draw_glossy_close, size)


def door_icon(size: int = 40) -> QPixmap:
    return door_back_icon(size)


def key_icon(size: int = 36) -> QPixmap:
    path = _ASSETS_IMAGES / "key.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setPen(QPen(QColor("#8B6914"), 2))
        p.setBrush(QColor("#FFD700"))
        p.drawEllipse(s // 4, s // 3, s // 3, s // 3)
        p.drawRect(s // 2, s // 2, s // 3, s // 12)
        p.drawRect(s * 2 // 3, s // 2, s // 12, s // 5)
        p.drawRect(s * 3 // 4, s // 2, s // 12, s // 4)

    return _pixmap(draw, size)


def document_icon(size: int = 28) -> QPixmap:
    path = _ASSETS_IMAGES / "report_sheet.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("white"))
        p.setPen(QPen(QColor("#333"), 1))
        p.drawRect(s // 5, 2, 3 * s // 5, s - 4)
        p.setPen(QPen(QColor("#0066CC"), 1))
        for i in range(3):
            p.drawLine(s // 4, s // 3 + i * 4, 3 * s // 4, s // 3 + i * 4)

    return _pixmap(draw, size)


def magnifier_icon(w: int = 120, h: int = 120) -> QPixmap:
    path = _ASSETS_IMAGES / "magnifier.png"
    if path.is_file():
        src = QPixmap(str(path))
        if not src.isNull():
            return src.scaled(
                w,
                h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    pm = QPixmap(w, h)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#333"), 3))
    p.setBrush(QColor(180, 220, 255, 120))
    p.drawEllipse(10, 10, 70, 70)
    p.setPen(QPen(QColor("#CC6600"), 5))
    p.drawLine(65, 65, 105, 105)
    p.end()
    return pm


def _menu_png(filename: str, size: int) -> QPixmap | None:
    """PNG из assets/images/menu/ (вырезка с оригинала) — приоритет над отрисовкой."""
    path = _MENU_ICON_DIR / filename
    if not path.is_file():
        return None
    src = QPixmap(str(path))
    if src.isNull():
        return None
    return src.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


def _serrated_disc_path(cx: float, cy: float, r_outer: float, r_inner: float, teeth: int = 18) -> QPainterPath:
    path = QPainterPath()
    pts: list[QPointF] = []
    for i in range(teeth * 2):
        ang = math.tau * i / (teeth * 2) - math.pi / 2
        r = r_outer if i % 2 == 0 else r_inner
        pts.append(QPointF(cx + r * math.cos(ang), cy + r * math.sin(ang)))
    path.addPolygon(QPolygonF(pts))
    path.closeSubpath()
    return path


def _paint_five_point_star(
    p: QPainter, cx: float, cy: float, outer_r: float, inner_r: float, fill: QColor
) -> None:
    pts: list[QPointF] = []
    for i in range(10):
        ang = math.pi / 2 + math.tau * i / 10
        r = outer_r if i % 2 == 0 else inner_r
        pts.append(QPointF(cx + r * math.cos(ang), cy - r * math.sin(ang)))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(fill)
    p.drawPolygon(QPolygonF(pts))


def _paint_star_badge(p: QPainter, s: int, stars: int) -> None:
    """Синий «медальон» с зубчатым краем и жёлтыми звёздами — как в Logic.exe."""
    pad = max(1, s // 16)
    cx, cy = s / 2, s / 2
    r_outer = s / 2 - pad
    r_inner = r_outer * 0.82

    p.setPen(QPen(QColor("#1a2848"), 1))
    p.setBrush(QColor("#1a2848"))
    p.drawPath(_serrated_disc_path(cx, cy, r_outer, r_inner))

    sphere_r = r_inner * 0.88
    grad = QRadialGradient(QPointF(cx - sphere_r * 0.25, cy - sphere_r * 0.35), sphere_r * 0.2)
    grad.setColorAt(0.0, QColor("#e8f4ff"))
    grad.setColorAt(0.35, QColor("#5eb0f0"))
    grad.setColorAt(0.75, QColor("#2470c8"))
    grad.setColorAt(1.0, QColor("#0a4088"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(grad)
    p.drawEllipse(QRectF(cx - sphere_r, cy - sphere_r, sphere_r * 2, sphere_r * 2))

    star_r = max(2.5, s * 0.11)
    step = star_r * 2.4
    gold = QColor("#ffcc00")
    if stars == 1:
        positions = [cx]
    else:
        span = step * (stars - 1)
        positions = [cx - span / 2 + i * step for i in range(stars)]
    for sx in positions:
        _paint_five_point_star(p, sx, cy + s * 0.02, star_r, star_r * 0.42, gold)


def _paint_grades_badge(p: QPainter, s: int) -> None:
    """Коллаж цифр оценок — как «Мои оценки» в оригинале."""
    def digit(val: str, x: int, y: int, color: QColor, alpha: int, px: int) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        c = QColor(color)
        c.setAlpha(alpha)
        p.setPen(QPen(c))
        f = QFont("Tahoma", px, QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(x, y, val)

    digit("4", int(s * 0.08), int(s * 0.22), QColor("#2d8a2d"), 200, max(7, s // 4))
    digit("3", int(s * 0.02), int(s * 0.52), QColor("#888888"), 120, max(6, s // 5))
    digit("5", int(s * 0.34), int(s * 0.12), QColor("#8b2252"), 140, max(8, s // 3))
    digit("5", int(s * 0.22), int(s * 0.38), QColor("#103080"), 255, max(11, s * 2 // 5))
    digit("2", int(s * 0.52), int(s * 0.55), QColor("#666666"), 100, max(6, s // 5))


def star_menu_icon(stars: int, size: int = 28) -> QPixmap:
    png_by_stars = {
        1: "olympiad_1star.png",
        2: "self_2stars.png",
        3: "diag_3stars.png",
    }
    name = png_by_stars.get(stars)
    if name:
        loaded = _menu_png(name, size)
        if loaded is not None:
            return loaded
    return _pixmap(lambda p, s: _paint_star_badge(p, s, stars), size)


def grades_menu_icon(size: int = 28) -> QPixmap:
    loaded = _menu_png("grades.png", size)
    if loaded is not None:
        return loaded
    return _pixmap(_paint_grades_badge, size)


def game_menu_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#5A4A9F"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(2, s // 3, s - 4, s // 3, 4, 4)
        p.setBrush(QColor("#333"))
        p.drawEllipse(s // 5, s // 2 - 2, 4, 4)
        p.drawEllipse(s - s // 5 - 4, s // 2 - 2, 4, 4)
        p.setBrush(QColor("#00AEEF"))
        p.drawRect(s // 3, s // 2 + 2, s // 3, 3)

    return _pixmap(draw, size)


def settings_menu_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, s - 1, s - 1)
        p.setPen(QPen(QColor("#FFD700"), 2))
        p.setBrush(QColor("#C0C0C0"))
        p.drawEllipse(s // 3, s // 4, s // 3, s // 3)
        p.drawRect(s // 2 + 2, s // 3, s // 4, 2)

    return _pixmap(draw, size)


def exit_menu_icon(size: int = 28) -> QPixmap:
    return exit_icon(size)


def icon_label(pm: QPixmap) -> QLabel:
    lbl = QLabel()
    lbl.setPixmap(pm)
    lbl.setFixedSize(pm.size())
    return lbl


def speaker_icon(size: int = SPEAKER_BTN_ICON) -> QPixmap:
    """Иконка озвучки условия задачи."""
    path = _ASSETS_IMAGES / "speaker.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        m = max(2, s // 20)
        # Глянцевая оранжевая сфера.
        sphere = QRadialGradient(s * 0.38, s * 0.32, s * 0.58)
        sphere.setColorAt(0.0, QColor("#FFE8A8"))
        sphere.setColorAt(0.35, QColor("#F0A040"))
        sphere.setColorAt(0.75, QColor("#D87820"))
        sphere.setColorAt(1.0, QColor("#A85010"))
        p.setPen(QPen(QColor("#7A4010"), max(1, s // 32)))
        p.setBrush(sphere)
        p.drawEllipse(m, m, s - 2 * m, s - 2 * m)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 110))
        p.drawEllipse(s // 5, s // 7, s * 45 // 100, s * 38 // 100)

        # Белый динамик (корпус + раструб).
        p.setBrush(QColor("#FFFFFF"))
        p.drawRect(s * 24 // 100, s * 39 // 100, s * 9 // 100, s * 22 // 100)
        p.drawPolygon(
            [
                QPoint(s * 31 // 100, s * 36 // 100),
                QPoint(s * 31 // 100, s * 64 // 100),
                QPoint(s * 47 // 100, s * 57 // 100),
                QPoint(s * 47 // 100, s * 43 // 100),
            ]
        )

        # Две дуги звука справа (как в оригинале).
        wave_pen = QPen(QColor("#FFFFFF"), max(2, s // 14))
        wave_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(wave_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        base_x = s * 48 // 100
        for idx, radius in enumerate((s * 9 // 100, s * 14 // 100)):
            x = base_x + idx * (s * 3 // 100)
            y = s // 2 - radius
            p.drawArc(x, y, 2 * radius, 2 * radius, 300 * 16, 120 * 16)

    return _pixmap(draw, size)


def nav_arrow_icon(direction: str = "right", size: int = 40) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#228B22"))
        p.setPen(QPen(QColor("#1A6B1A"), 1))
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setPen(QPen(QColor("white"), 3))
        if direction == "left":
            p.drawLine(s * 3 // 5, s // 3, s * 2 // 5, s // 2)
            p.drawLine(s * 2 // 5, s // 2, s * 3 // 5, s * 2 // 3)
        else:
            p.drawLine(s * 2 // 5, s // 3, s * 3 // 5, s // 2)
            p.drawLine(s * 3 // 5, s // 2, s * 2 // 5, s * 2 // 3)

    return _pixmap(draw, size)


def _scaled_png_fitted(path: Path, max_size: int) -> QPixmap | None:
    if not path.is_file():
        return None
    src = QPixmap(str(path))
    if src.isNull():
        return None
    cropped = _crop_transparent(src)
    return cropped.scaled(
        max_size,
        max_size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


def rocket_icon(size: int = 140) -> QPixmap:
    path = _ASSETS_IMAGES / "rocket.png"
    loaded = _scaled_png_fitted(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        body = QColor("#FF3B1F")
        wing = QColor("#FFD400")
        dark = QColor("#A02010")

        # Body.
        p.setPen(QPen(dark, max(1, s // 55)))
        p.setBrush(body)
        p.drawRoundedRect(s * 28 // 100, s * 18 // 100, s * 44 // 100, s * 32 // 100, 18, 18)

        # Nose.
        p.setBrush(body)
        p.drawPolygon(
            [
                QPoint(s * 72 // 100, s * 24 // 100),
                QPoint(s * 88 // 100, s * 34 // 100),
                QPoint(s * 72 // 100, s * 44 // 100),
            ]
        )

        # Window stripe.
        p.setBrush(wing)
        p.setPen(QPen(QColor("#996E00"), max(1, s // 70)))
        p.drawRoundedRect(s * 42 // 100, s * 23 // 100, s * 16 // 100, s * 22 // 100, 8, 8)

        # Wings.
        p.setPen(QPen(QColor("#996E00"), max(1, s // 70)))
        p.setBrush(wing)
        p.drawPolygon(
            [
                QPoint(s * 37 // 100, s * 50 // 100),
                QPoint(s * 25 // 100, s * 63 // 100),
                QPoint(s * 41 // 100, s * 59 // 100),
            ]
        )
        p.drawPolygon(
            [
                QPoint(s * 52 // 100, s * 50 // 100),
                QPoint(s * 45 // 100, s * 70 // 100),
                QPoint(s * 58 // 100, s * 58 // 100),
            ]
        )

        # Flame.
        p.setPen(QPen(QColor("#B03010"), max(1, s // 75)))
        p.setBrush(QColor("#FFB000"))
        p.drawPolygon(
            [
                QPoint(s * 26 // 100, s * 31 // 100),
                QPoint(s * 15 // 100, s * 34 // 100),
                QPoint(s * 26 // 100, s * 39 // 100),
            ]
        )

    return _pixmap(draw, size)


def task_arrow_icon(size: int = 18) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#00AEEF"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(
            [
                QPoint(2, 2),
                QPoint(s - 2, s // 2),
                QPoint(2, s - 2),
            ]
        )

    return _pixmap(draw, size)


def task_check_icon(size: int = 18) -> QPixmap:
    return check_icon(size)


def task_wrong_icon(size: int = 18) -> QPixmap:
    """Красная пометка неверного ответа в списке задач."""
    return forbid_icon(size)


def footprints_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    path = _ASSETS_IMAGES / "footprints.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        for dx, dy in ((s // 5, s // 3), (s // 2, s // 4)):
            p.drawEllipse(dx, dy, s // 4, s // 3)
            p.drawEllipse(dx + 4, dy + s // 4, s // 5, s // 4)

    return _pixmap(draw, size)


def admin_gear_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    path = _ASSETS_IMAGES / "admin_gear.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setPen(QPen(QColor("#C0C0C0"), 2))
        p.setBrush(QColor("#E8E8E8"))
        cx, cy, r = s // 2, s // 2, s // 5
        for i in range(8):
            a = i * math.pi / 4
            p.drawRect(
                int(cx + math.cos(a) * r - 2),
                int(cy + math.sin(a) * r - 2),
                4,
                4,
            )
        p.drawEllipse(cx - r // 2, cy - r // 2, r, r)

    return _pixmap(draw, size)


def registration_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    path = _ASSETS_IMAGES / "registration.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#F5F5F5"))
        p.setPen(QPen(QColor("#333"), 1))
        p.drawRoundedRect(s // 6, s // 5, 2 * s // 3, 3 * s // 5, 4, 4)
        p.setBrush(QColor("#87CEEB"))
        p.drawRect(s // 4, s // 3, s // 2, s // 4)
        p.setPen(QPen(QColor("#CC6600"), 2))
        p.drawLine(s // 2, s * 2 // 3, s * 3 // 4, s - 4)

    return _pixmap(draw, size)


def power_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    path = _ASSETS_IMAGES / "power.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#CC0000"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setPen(QPen(QColor("white"), 3))
        p.drawArc(s // 4, s // 6, s // 2, s // 2, 45 * 16, 270 * 16)
        p.drawLine(s // 2, s // 6, s // 2, s // 2)

    return _pixmap(draw, size)


def person_key_icon(size: int = 48) -> QPixmap:
    path = _ASSETS_IMAGES / "person_key.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#D4A84B"))
        p.setPen(QPen(QColor("#333"), 1))
        p.drawEllipse(s // 4, 4, s // 2, s // 2)
        p.drawRoundedRect(s // 3, s // 2 + 2, s // 3, s // 3, 3, 3)
        p.setPen(QPen(QColor("#8B6914"), 2))
        p.setBrush(QColor("#FFD700"))
        p.drawEllipse(s - s // 3, s // 2, s // 4, s // 4)

    return _pixmap(draw, size)


def eye_open_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setPen(QPen(QColor("#222222"), max(2, s // 14)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(s // 5, s // 3, 3 * s // 5, s // 3)
        p.setBrush(QColor("#222222"))
        p.drawEllipse(s * 2 // 5, s * 2 // 5, s // 5, s // 5)

    return _pixmap(draw, size)


def eye_closed_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setPen(QPen(QColor("#222222"), max(2, s // 14)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(s // 5, s // 3, 3 * s // 5, s // 3)
        p.drawLine(s // 6, s * 5 // 6, s * 5 // 6, s // 6)

    return _pixmap(draw, size)


def save_disk_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    path = _ASSETS_IMAGES / "save_disk.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded

    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#444"))
        p.setPen(QPen(QColor("#222")))
        p.drawRect(s // 5, 2, 3 * s // 5, s - 6)
        p.setBrush(QColor("#888"))
        p.drawRect(s // 4, 2, s // 2, s // 5)
        p.setBrush(QColor("#0066CC"))
        p.drawRect(s // 3, s // 2, s // 3, s // 3)

    return _pixmap(draw, size)


def animal_grade_icon(size: int = ACTION_BTN_ICON) -> QPixmap:
    """Иконка «Оценка животными»."""
    path = _ASSETS_IMAGES / "animal_grade.png"
    loaded = _tight_scaled_png(path, size)
    if loaded is not None:
        return loaded
    return document_icon(size)
