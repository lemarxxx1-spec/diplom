from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QFont, QIcon, QColor
from PyQt6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QVBoxLayout,
    QWidget,
)

from screens.lesson_catalog import (
    DIAG_LESSON_TREE,
    OLYMPIAD_LESSON_TREE,
    PRESCHOOL_LESSON_TREE,
    TRAINING_LESSON_TREE,
)
from services.lesson_progress import get_user_grades
from services.olympiad_history import load_attempts
from ui.constants import SERIF, SANS, grade_color
from ui.icons import document_icon, door_icon
from ui.lesson_tree import populate_lesson_tree, setup_lesson_tree
from ui.state import APP_STATE
from ui.table_utils import lock_table_columns
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter


def _last_attempt_date(attempts: list[dict], lesson_id: str) -> str:
    for attempt in attempts:
        if attempt.get("lesson_id") == lesson_id:
            return str(attempt.get("started_at", ""))
    return ""


class GradesScreen(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)

        hdr = QHBoxLayout()
        title = QLabel("Мои оценки")
        title.setObjectName("screenTitle")
        title.setFont(QFont(SERIF, 20, QFont.Weight.Bold))
        hdr.addWidget(title)
        doc = QLabel()
        doc.setPixmap(document_icon(28))
        hdr.addWidget(doc)
        hdr.addStretch()
        lay.addLayout(hdr)

        self.info = QLabel()
        self.info.setFont(QFont(SANS, 10))
        lay.addWidget(self.info)

        self.tabs = QTabWidget()

        self.olympiad_tree = QTreeWidget()
        setup_lesson_tree(self.olympiad_tree)
        olympiad_wrap = QWidget()
        olympiad_lay = QVBoxLayout(olympiad_wrap)
        olympiad_lay.setContentsMargins(0, 0, 0, 0)
        olympiad_lay.addWidget(self.olympiad_tree)
        self.tabs.addTab(olympiad_wrap, "Олимпиадная подготовка")

        self.training_tree = QTreeWidget()
        setup_lesson_tree(self.training_tree)
        training_wrap = QWidget()
        training_lay = QVBoxLayout(training_wrap)
        training_lay.setContentsMargins(0, 0, 0, 0)
        training_lay.addWidget(self.training_tree)
        self.tabs.addTab(training_wrap, "Обучение")

        self.diag_tree = QTreeWidget()
        setup_lesson_tree(self.diag_tree)
        diag_wrap = QWidget()
        diag_lay = QVBoxLayout(diag_wrap)
        diag_lay.setContentsMargins(0, 0, 0, 0)
        diag_lay.addWidget(self.diag_tree)
        self.tabs.addTab(diag_wrap, "Диагностика")

        history_tab = QWidget()
        history_lay = QVBoxLayout(history_tab)
        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(
            ["Наименование", "Оценка", "Дата", "Правильность (%)", "Эффективность"]
        )
        lock_table_columns(self.history_table, [None, 56, 150, 110, 110])
        history_lay.addWidget(self.history_table)
        self.tabs.addTab(history_tab, "Журнал попыток")

        lay.addWidget(self.tabs, stretch=1)

        actions = QGroupBox("Управление")
        a = QHBoxLayout(actions)
        back = GoldenActionButton("Назад", QIcon(door_icon(32)))
        back.clicked.connect(self.back_requested.emit)
        a.addWidget(back)
        a.addStretch()
        lay.addWidget(actions)
        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def refresh(self) -> None:
        self.info.setText(
            f"{APP_STATE.user_name}, Дошкольник ({APP_STATE.user_age})\n"
            "0 уровень (Дошкольники)"
        )
        self.footer.refresh()

        olympiad_only = PRESCHOOL_LESSON_TREE[:3]
        populate_lesson_tree(self.olympiad_tree, olympiad_only)
        populate_lesson_tree(self.training_tree, TRAINING_LESSON_TREE)
        populate_lesson_tree(self.diag_tree, DIAG_LESSON_TREE)

        self._fill_history()

    def _fill_history(self) -> None:
        self.history_table.setRowCount(0)
        attempts = load_attempts(APP_STATE.user_name)
        grades = get_user_grades(APP_STATE.user_name)
        lesson_titles = {
            lesson_id: title
            for _cat, lessons in OLYMPIAD_LESSON_TREE
            for lesson_id, title in lessons
        }

        for attempt in attempts:
            lesson_id = str(attempt.get("lesson_id", ""))
            title = lesson_titles.get(lesson_id, lesson_id)
            row = self.history_table.rowCount()
            self.history_table.insertRow(row)
            self.history_table.setItem(row, 0, QTableWidgetItem(title))
            grade = int(attempt.get("grade", grades.get(lesson_id, 2)))
            grade_item = QTableWidgetItem(str(grade))
            grade_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            grade_item.setForeground(QBrush(QColor(grade_color(grade))))
            grade_item.setFont(QFont(SANS, 10, QFont.Weight.Bold))
            self.history_table.setItem(row, 1, grade_item)
            self.history_table.setItem(
                row, 2, QTableWidgetItem(str(attempt.get("started_at", "")))
            )
            self.history_table.setItem(
                row, 3, QTableWidgetItem(str(attempt.get("correct_pct", 0)))
            )
            self.history_table.setItem(
                row, 4, QTableWidgetItem(str(attempt.get("efficiency", "0")))
            )

        if self.history_table.rowCount():
            self.history_table.selectRow(0)
