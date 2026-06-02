from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QFont, QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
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
from services.users import load_users
from ui.constants import SERIF, SANS, grade_color
from services.data_loader import load_json
from ui.icons import ACTION_BTN_ICON, document_icon, door_back_icon
from ui.lesson_tree import (
    populate_lesson_tree,
    populate_task_type_tree,
    setup_lesson_tree,
)
from ui.state import APP_STATE
from ui.table_utils import lock_table_columns
from ui.widgets.common import GoldenActionButton, StatusFooter
from ui.widgets.report_selection import ReportSelectionPanel

# Вкладки контента «Мои оценки» ↔ тип работы для отчётов.
_TAB_OLYMPIAD = 0
_TAB_SELF = 1
_TAB_TRAINING = 2
_TAB_DIAG = 3
_TAB_JOURNAL = 4

_WORK_TAB = {
    "olympiad": _TAB_OLYMPIAD,
    "self": _TAB_SELF,
    "diag": _TAB_DIAG,
}


class GradesScreen(QWidget):
    back_requested = pyqtSignal()
    params_requested = pyqtSignal(str, str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._block_tab_sync = False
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

        self.user_row = QHBoxLayout()
        self.user_row.addWidget(QLabel("Обучаемый:"))
        self.user_combo = QComboBox()
        self.user_combo.setToolTip("Выбор обучаемого для группового режима")
        self.user_combo.currentIndexChanged.connect(self.refresh)
        self.user_row.addWidget(self.user_combo, stretch=1)
        self.user_row_w = QWidget()
        self.user_row_w.setLayout(self.user_row)
        self.user_row_w.setVisible(False)
        lay.addWidget(self.user_row_w)

        self.tabs = QTabWidget()
        self.olympiad_tree = QTreeWidget()
        setup_lesson_tree(self.olympiad_tree)
        self.tabs.addTab(self.olympiad_tree, "Олимпиадная подготовка")

        self.self_tree = QTreeWidget()
        setup_lesson_tree(self.self_tree)
        self.tabs.addTab(self.self_tree, "Самостоятельная работа")

        self.training_tree = QTreeWidget()
        setup_lesson_tree(self.training_tree)
        self.tabs.addTab(self.training_tree, "Обучение")

        self.diag_tree = QTreeWidget()
        setup_lesson_tree(self.diag_tree)
        self.tabs.addTab(self.diag_tree, "Диагностика")

        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(
            ["Наименование", "Оценка", "Дата", "Правильность (%)", "Эффективность"]
        )
        lock_table_columns(self.history_table, [None, 56, 150, 110, 110])
        self.tabs.addTab(self.history_table, "Журнал попыток")
        self.tabs.currentChanged.connect(self._on_content_tab_changed)
        lay.addWidget(self.tabs, stretch=1)

        self.report_panel = ReportSelectionPanel()
        self.report_panel.set_work_type("olympiad")
        self.report_panel.params_requested.connect(self._on_report_run)
        self.report_panel.work_type_changed.connect(self._on_work_type_changed)
        self.report_panel.scope_changed.connect(self._on_scope_changed)
        lay.addWidget(self.report_panel)

        actions = QGroupBox("Управление")
        a = QHBoxLayout(actions)
        back = GoldenActionButton("Назад", door_back_icon(ACTION_BTN_ICON))
        back.clicked.connect(self.back_requested.emit)
        a.addWidget(back)
        a.addStretch()
        lay.addWidget(actions)
        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def _on_report_run(self, work_type: str, report_name: str, kind_is_report: bool) -> None:
        if not report_name:
            QMessageBox.information(self, "СИРС", "Выберите отчет или диаграмму!")
            return
        self.params_requested.emit(work_type, report_name, kind_is_report)

    def _on_work_type_changed(self, work_type: str) -> None:
        tab_idx = _WORK_TAB.get(work_type)
        if tab_idx is None:
            return
        self._block_tab_sync = True
        self.tabs.setCurrentIndex(tab_idx)
        self._block_tab_sync = False

    def _on_content_tab_changed(self, index: int) -> None:
        if self._block_tab_sync:
            return
        reverse = {v: k for k, v in _WORK_TAB.items()}
        work_type = reverse.get(index)
        if work_type:
            self.report_panel.set_work_type(work_type)

    def _on_scope_changed(self, group: bool) -> None:
        self.user_row_w.setVisible(group)
        self.refresh()

    def _active_user_key(self) -> str:
        if self.report_panel.is_group_mode and self.user_combo.count():
            return self.user_combo.currentData() or APP_STATE.user_name
        return APP_STATE.user_name

    def _reload_user_combo(self) -> None:
        current = self._active_user_key()
        self.user_combo.blockSignals(True)
        self.user_combo.clear()
        for user in load_users():
            label = user.display_name or user.id
            if user.group:
                label = f"{label} (гр. {user.group})"
            self.user_combo.addItem(label, user.display_name)
        idx = max(0, self.user_combo.findData(current))
        self.user_combo.setCurrentIndex(idx)
        self.user_combo.blockSignals(False)

    def refresh(self) -> None:
        self.info.setText(
            f"{APP_STATE.user_name}, Дошкольник ({APP_STATE.user_age})\n"
            "0 уровень (Дошкольники)"
        )
        self.footer.refresh()
        self._reload_user_combo()

        user_key = self._active_user_key()
        olympiad_only = PRESCHOOL_LESSON_TREE[:3]
        populate_lesson_tree(self.olympiad_tree, olympiad_only, user_key=user_key)
        populate_task_type_tree(
            self.self_tree,
            load_json("task_types_preschool.json"),
            user_key=user_key,
        )
        populate_lesson_tree(self.training_tree, TRAINING_LESSON_TREE, user_key=user_key)
        populate_lesson_tree(self.diag_tree, DIAG_LESSON_TREE, user_key=user_key)
        self._fill_history(user_key)

    def _fill_history(self, user_key: str) -> None:
        self.history_table.setRowCount(0)
        lesson_titles = {
            lesson_id: title
            for _cat, lessons in OLYMPIAD_LESSON_TREE
            for lesson_id, title in lessons
        }

        if self.report_panel.is_group_mode:
            users = [u.display_name for u in load_users()]
        else:
            users = [user_key]

        for name in users:
            attempts = load_attempts(name)
            grades = get_user_grades(name)
            for attempt in attempts:
                lesson_id = str(attempt.get("lesson_id", ""))
                title = lesson_titles.get(lesson_id, lesson_id)
                if self.report_panel.is_group_mode:
                    title = f"{name}: {title}"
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
