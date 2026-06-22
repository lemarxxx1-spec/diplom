from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPalette
from PyQt6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QTreeWidget, QTreeWidgetItem

from services.lesson_progress import get_grade
from ui.constants import SANS, grade_color
from ui.state import APP_STATE
from ui.table_utils import lock_tree_columns


def _grade_text(grade: int | None) -> str:
    return str(grade) if grade else "○"


def style_grade_cell(item: QTreeWidgetItem, column: int, grade: int | None) -> None:
    item.setText(column, _grade_text(grade))
    item.setTextAlignment(column, Qt.AlignmentFlag.AlignCenter)
    if grade:
        color = QColor(grade_color(grade))
        item.setForeground(column, QBrush(color))
        item.setData(column, Qt.ItemDataRole.ForegroundRole, QBrush(color))
        item.setFont(column, QFont(SANS, 10, QFont.Weight.Bold))
    else:
        gray = QColor("#666666")
        item.setForeground(column, QBrush(gray))
        item.setData(column, Qt.ItemDataRole.ForegroundRole, QBrush(gray))


class GradeColumnDelegate(QStyledItemDelegate):
    """Оценки в колонке «Оценка» всегда рисуются цветом, даже при выделении строки."""

    def paint(self, painter, option, index) -> None:
        if index.column() != 0:
            super().paint(painter, option, index)
            return

        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "").strip()
        if not text or text == "○":
            super().paint(painter, option, index)
            return

        try:
            color = QColor(grade_color(int(text)))
        except ValueError:
            super().paint(painter, option, index)
            return

        opt = QStyleOptionViewItem(option)
        opt.palette.setColor(QPalette.ColorRole.Text, color)
        opt.palette.setColor(QPalette.ColorRole.HighlightedText, color)
        font = opt.font
        font.setBold(True)
        opt.font = font
        super().paint(painter, opt, index)


def populate_lesson_tree(
    tree: QTreeWidget,
    categories: list[tuple[str, list[tuple[str, str]]]],
    *,
    user_key: str | None = None,
) -> None:
    user_key = user_key or APP_STATE.user_name
    tree.clear()
    bold = QFont(SANS, 10, QFont.Weight.Bold)
    first_lesson: QTreeWidgetItem | None = None

    for category, lessons in categories:
        cat = QTreeWidgetItem(["", category])
        cat.setFont(1, bold)
        cat.setFlags(Qt.ItemFlag.ItemIsEnabled)
        cat.setExpanded(True)
        for lesson_id, title in lessons:
            grade = get_grade(user_key, lesson_id)
            lesson = QTreeWidgetItem(["", title])
            lesson.setData(0, Qt.ItemDataRole.UserRole, lesson_id)
            style_grade_cell(lesson, 0, grade)
            lesson.setFont(1, bold)
            cat.addChild(lesson)
            if first_lesson is None:
                first_lesson = lesson
        tree.addTopLevelItem(cat)

    if first_lesson is not None:
        tree.setCurrentItem(first_lesson)


def populate_task_type_tree(
    tree: QTreeWidget,
    task_types: list[str],
    *,
    user_key: str | None = None,
) -> None:
    """Оценки по типам задач (самостоятельная работа)."""
    from services.task_type_progress import get_type_grade

    user_key = user_key or APP_STATE.user_name
    tree.clear()
    bold = QFont(SANS, 10, QFont.Weight.Bold)
    for name in task_types:
        grade = get_type_grade(user_key, name)
        item = QTreeWidgetItem(["", name])
        style_grade_cell(item, 0, grade)
        item.setFont(1, bold)
        tree.addTopLevelItem(item)
    if tree.topLevelItemCount():
        tree.setCurrentItem(tree.topLevelItem(0))


def setup_lesson_tree(tree: QTreeWidget) -> None:
    tree.setHeaderLabels(["Оценка", "Наименование"])
    lock_tree_columns(tree, [52, None])
    tree.setItemDelegateForColumn(0, GradeColumnDelegate(tree))
