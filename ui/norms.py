from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPalette
from PyQt6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QTableWidgetItem

from ui.constants import (
    GRADE_COLOR_GREEN,
    GRADE_COLOR_RED,
    GRADE_COLOR_YELLOW,
    SANS,
    TEXT,
)

NORM_BELOW = "Ниже нормы"
NORM_SLIGHTLY_BELOW = "Немного ниже нормы"
NORM_OK = "Норма"
NORM_SLIGHTLY_ABOVE = "Немного выше нормы"


def norm_grade_for_diag_answer(is_correct: bool) -> int:
    """Оценка нормы по одному ответу в диагностике (не накопленный прогресс)."""
    return 4 if is_correct else 2


def norm_label_from_grade(grade: int) -> str:
    if grade <= 2:
        return NORM_BELOW
    if grade == 3:
        return NORM_SLIGHTLY_BELOW
    if grade == 4:
        return NORM_OK
    return NORM_SLIGHTLY_ABOVE


def norm_color_from_grade(grade: int) -> str:
    """Цвета норм по той же шкале, что и оценки (4 = «Норма» — чёрный текст)."""
    if grade <= 2:
        return GRADE_COLOR_RED
    if grade == 3:
        return GRADE_COLOR_YELLOW
    if grade == 4:
        return TEXT
    return GRADE_COLOR_GREEN


def grade_from_percent(correct: int, total: int) -> int:
    if total <= 0:
        return 2
    pct = correct / total * 100
    if pct >= 100:
        return 5
    if pct >= 75:
        return 4
    if pct >= 50:
        return 3
    if pct >= 25:
        return 2
    return 2


def style_norm_item(item: QTableWidgetItem, grade: int | None) -> None:
    if grade is None:
        item.setText("")
        return
    color = QColor(norm_color_from_grade(grade))
    item.setText(norm_label_from_grade(grade))
    item.setData(Qt.ItemDataRole.UserRole, grade)
    item.setForeground(QBrush(color))
    item.setFont(QFont(SANS, 10, QFont.Weight.Bold))


class NormColumnDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index) -> None:
        grade = index.data(Qt.ItemDataRole.UserRole)
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "").strip()
        if grade is None or not text:
            super().paint(painter, option, index)
            return

        try:
            color = QColor(norm_color_from_grade(int(grade)))
        except (TypeError, ValueError):
            super().paint(painter, option, index)
            return

        opt = QStyleOptionViewItem(option)
        opt.palette.setColor(QPalette.ColorRole.Text, color)
        opt.palette.setColor(QPalette.ColorRole.HighlightedText, color)
        font = opt.font
        font.setBold(True)
        opt.font = font
        super().paint(painter, opt, index)
