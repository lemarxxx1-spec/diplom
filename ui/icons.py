from __future__ import annotations

import math

from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QLabel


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
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#228B22"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setPen(QPen(QColor("white"), 3))
        p.drawLine(s // 5, s // 2, s // 2, 3 * s // 4)
        p.drawLine(s // 2, 3 * s // 4, 4 * s // 5, s // 4)

    return _pixmap(draw, size)


def forbid_icon(size: int = 40) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#CC0000"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setPen(QPen(QColor("white"), 3))
        p.drawLine(s // 4, s // 4, 3 * s // 4, 3 * s // 4)
        p.drawLine(3 * s // 4, s // 4, s // 4, 3 * s // 4)

    return _pixmap(draw, size)


def door_icon(size: int = 40) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#8B4513"))
        p.setPen(QPen(QColor("#333")))
        p.drawRect(s // 4, s // 6, s // 2, 2 * s // 3)
        p.setBrush(QColor("#0066CC"))
        p.drawRect(s // 8, s // 3, s // 8, s // 6)

    return _pixmap(draw, size)


def key_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setPen(QPen(QColor("#8B6914"), 2))
        p.setBrush(QColor("#FFD700"))
        p.drawEllipse(s // 4, s // 3, s // 3, s // 3)
        p.drawRect(s // 2, s // 2, s // 3, s // 12)
        p.drawRect(s * 2 // 3, s // 2, s // 12, s // 5)
        p.drawRect(s * 3 // 4, s // 2, s // 12, s // 4)

    return _pixmap(draw, size)


def document_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("white"))
        p.setPen(QPen(QColor("#333"), 1))
        p.drawRect(s // 5, 2, 3 * s // 5, s - 4)
        p.setPen(QPen(QColor("#0066CC"), 1))
        for i in range(3):
            p.drawLine(s // 4, s // 3 + i * 4, 3 * s // 4, s // 3 + i * 4)

    return _pixmap(draw, size)


def magnifier_icon(w: int = 120, h: int = 120) -> QPixmap:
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


def star_menu_icon(stars: int, size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, s - 1, s - 1)
        p.setPen(QPen(QColor("#FFD700"), 1))
        p.setBrush(QColor("#FFD700"))
        for i in range(stars):
            cx = s // 3 + i * 5
            p.drawEllipse(cx, s // 3, 5, 5)

    return _pixmap(draw, size)


def grades_menu_icon(size: int = 28) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, s - 1, s - 1)
        p.setPen(QPen(QColor("white")))
        f = QFont("Tahoma", max(10, s // 2), QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(0, 0, s, s, int(Qt.AlignmentFlag.AlignCenter), "5")

    return _pixmap(draw, size)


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
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, s - 1, s - 1)
        p.setPen(QPen(QColor("#87CEEB"), 1))
        p.setBrush(QColor("#87CEEB"))
        for dx, dy in ((s // 4, s // 3), (s // 2, s // 4), (3 * s // 4, s // 3)):
            p.drawEllipse(dx, dy, 5, 5)

    return _pixmap(draw, size)


def icon_label(pm: QPixmap) -> QLabel:
    lbl = QLabel()
    lbl.setPixmap(pm)
    lbl.setFixedSize(pm.size())
    return lbl


def speaker_icon(size: int = 48) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#C87830"))
        p.setPen(QPen(QColor("#8B4513"), 1))
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setBrush(QColor("#E8A040"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(s // 4, s // 4, s // 2, s // 2)
        p.setBrush(QColor("white"))
        p.drawPolygon(
            [
                QPoint(s * 3 // 8, s * 5 // 16),
                QPoint(s * 3 // 8, s * 11 // 16),
                QPoint(s * 5 // 8, s * 11 // 16),
                QPoint(s * 5 // 8, s * 5 // 16),
            ]
        )
        p.drawRect(s * 5 // 8, s * 9 // 32, s // 8, s // 4)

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


def rocket_icon(size: int = 140) -> QPixmap:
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
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#333333"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRect(1, 1, s - 2, s - 2)
        p.setPen(QPen(QColor("white"), 2))
        p.drawLine(4, s // 2, s // 3, s * 2 // 3)
        p.drawLine(s // 3, s * 2 // 3, s - 4, s // 4)

    return _pixmap(draw, size)


def footprints_icon(size: int = 40) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#0066CC"))
        p.setPen(Qt.PenStyle.NoPen)
        for dx, dy in ((s // 5, s // 3), (s // 2, s // 4)):
            p.drawEllipse(dx, dy, s // 4, s // 3)
            p.drawEllipse(dx + 4, dy + s // 4, s // 5, s // 4)

    return _pixmap(draw, size)


def admin_gear_icon(size: int = 40) -> QPixmap:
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


def registration_icon(size: int = 40) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#F5F5F5"))
        p.setPen(QPen(QColor("#333"), 1))
        p.drawRoundedRect(s // 6, s // 5, 2 * s // 3, 3 * s // 5, 4, 4)
        p.setBrush(QColor("#87CEEB"))
        p.drawRect(s // 4, s // 3, s // 2, s // 4)
        p.setPen(QPen(QColor("#CC6600"), 2))
        p.drawLine(s // 2, s * 2 // 3, s * 3 // 4, s - 4)

    return _pixmap(draw, size)


def power_icon(size: int = 40) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#CC0000"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, s - 4, s - 4)
        p.setPen(QPen(QColor("white"), 3))
        p.drawArc(s // 4, s // 6, s // 2, s // 2, 45 * 16, 270 * 16)
        p.drawLine(s // 2, s // 6, s // 2, s // 2)

    return _pixmap(draw, size)


def person_key_icon(size: int = 36) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#D4A84B"))
        p.setPen(QPen(QColor("#333"), 1))
        p.drawEllipse(s // 4, 4, s // 2, s // 2)
        p.drawRoundedRect(s // 3, s // 2 + 2, s // 3, s // 3, 3, 3)
        p.setPen(QPen(QColor("#8B6914"), 2))
        p.setBrush(QColor("#FFD700"))
        p.drawEllipse(s - s // 3, s // 2, s // 4, s // 4)

    return _pixmap(draw, size)


def save_disk_icon(size: int = 32) -> QPixmap:
    def draw(p: QPainter, s: int) -> None:
        p.setBrush(QColor("#444"))
        p.setPen(QPen(QColor("#222")))
        p.drawRect(s // 5, 2, 3 * s // 5, s - 6)
        p.setBrush(QColor("#888"))
        p.drawRect(s // 4, 2, s // 2, s // 5)
        p.setBrush(QColor("#0066CC"))
        p.drawRect(s // 3, s // 2, s // 3, s // 3)

    return _pixmap(draw, size)
