from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QStackedWidget,
    QTreeWidget,
    QVBoxLayout,
    QWidget,
)

from screens.lesson_catalog import DIAG_LESSON_TREE
from tasks.olympiad_loader import load_lesson
from ui.constants import APP_TITLE
from ui.dialogs import confirm_yes_no
from ui.lesson_tree import populate_lesson_tree, setup_lesson_tree
from ui.state import APP_STATE
from ui.icons import ACTION_BTN_ICON, door_back_icon, start_icon
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter
from ui.widgets.param_wizard import ParamWizardPage
from ui.widgets.search_panel import SearchPanel
from services.data_loader import load_json

LEVELS = [x["name"] for x in load_json("levels.json")]


class DiagWizard(QWidget):
    start_requested = pyqtSignal(str)
    show_results = pyqtSignal()
    back_to_menu = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        self.header = ScreenHeader("Диагностика")
        lay.addWidget(self.header)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack, stretch=1)

        self.page_level = ParamWizardPage(
            "Выберите уровень",
            ["Уровень", "Урок"],
            ["Балл", "Наименование"],
            LEVELS,
            len(LEVELS),
            "по уровню:",
            mode="radio",
            wizard_steps=2,
            wizard_step_index=0,
        )

        self.page_lessons = QWidget()
        lesson_lay = QVBoxLayout(self.page_lessons)
        group = QGroupBox("Выберите урок")
        g = QHBoxLayout(group)

        left = QVBoxLayout()
        tabs = QLabel("► Уровень     ► Урок")
        tabs.setStyleSheet("font-weight:bold; padding:4px;")
        left.addWidget(tabs)

        self.tree = QTreeWidget()
        setup_lesson_tree(self.tree)
        self.search = SearchPanel(8, "по уроку:")
        self.search.edit.setPlaceholderText("Поиск...")
        self.search.edit.textChanged.connect(self._filter_tree)
        left.addWidget(self.tree)
        g.addWidget(self._wrap(left), stretch=3)
        g.addWidget(self.search, stretch=1)
        lesson_lay.addWidget(group, stretch=1)

        actions = QGroupBox("Выберите действие")
        a = QHBoxLayout(actions)
        self.start_btn = GoldenActionButton("Начать диагностику", start_icon(ACTION_BTN_ICON))
        self.start_btn.clicked.connect(self._start)
        self.results_btn = GoldenActionButton("Результаты")
        self.results_btn.clicked.connect(self.show_results.emit)
        self.back_btn = GoldenActionButton("Назад", door_back_icon(ACTION_BTN_ICON))
        self.back_btn.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        a.addWidget(self.start_btn)
        a.addWidget(self.results_btn)
        a.addWidget(self.back_btn)
        lesson_lay.addWidget(actions)

        self.stack.addWidget(self.page_level)
        self.stack.addWidget(self.page_lessons)
        self.page_level.set_active_tab(0, ["Уровень", "Урок"])
        self.page_level.next_clicked.connect(self._level_next)
        self.page_level.back_clicked.connect(self.back_to_menu.emit)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def _wrap(self, layout: QVBoxLayout) -> QWidget:
        w = QWidget()
        w.setLayout(layout)
        return w

    def refresh_grades(self) -> None:
        populate_lesson_tree(self.tree, DIAG_LESSON_TREE)
        self._filter_tree(self.search.text())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_grades()
        self.footer.refresh()

    def _filter_tree(self, text: str) -> None:
        text = text.lower().strip()
        visible = 0
        for i in range(self.tree.topLevelItemCount()):
            cat = self.tree.topLevelItem(i)
            cat_visible = False
            for j in range(cat.childCount()):
                lesson = cat.child(j)
                show = not text or text in lesson.text(1).lower()
                lesson.setHidden(not show)
                if show:
                    cat_visible = True
                    visible += 1
            cat.setHidden(not cat_visible)
        self.search.set_count(visible)

    def reset(self) -> None:
        APP_STATE.reset_params()
        APP_STATE.mode = "diag"
        APP_STATE.level_id = 0
        self.stack.setCurrentIndex(0)
        self.page_level.select_names(LEVELS[:1])
        self.page_level.next_btn.setEnabled(bool(LEVELS))
        self.footer.refresh()

    def _level_next(self) -> None:
        idx = self.page_level.selected_indices()
        if not idx:
            return
        APP_STATE.level_id = 0
        self.stack.setCurrentIndex(1)
        self.refresh_grades()
        self.page_level.set_active_tab(0, ["Уровень", "Урок"])

    def _start(self) -> None:
        item = self.tree.currentItem()
        if not item or item.childCount() > 0:
            QMessageBox.warning(self, "СИРС", "Выберите урок в списке.")
            return
        lesson_id = item.data(0, Qt.ItemDataRole.UserRole)
        if not lesson_id:
            QMessageBox.warning(self, "СИРС", "Выберите урок в списке.")
            return
        agreed = confirm_yes_no(
            self,
            title=APP_TITLE,
            text=f'Выбранные компоненты для тестирования:\n1. "{item.text(1)}"\n\nНачать?',
        )
        if agreed:
            try:
                lesson = load_lesson(str(lesson_id))
            except Exception:
                lesson = None
            if not lesson or not lesson.tasks:
                QMessageBox.warning(
                    self,
                    "Диагностика",
                    "Урок не загружен или в нём нет задач.\n\n"
                    "Выполните экспорт из SIRS:\n"
                    "python tools/export_sirs_preschool_lessons.py",
                )
                return
            self.start_requested.emit(str(lesson_id))
