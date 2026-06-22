from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QTreeWidget,
    QVBoxLayout,
    QWidget,
)

from screens.lesson_catalog import OLYMPIAD_LESSON_TREE
from tasks.olympiad_loader import load_lesson
from ui.constants import APP_TITLE
from ui.dialogs import confirm_yes_no
from ui.lesson_tree import populate_lesson_tree, setup_lesson_tree
from ui.icons import ACTION_BTN_ICON, door_back_icon, start_icon
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter
from ui.widgets.search_panel import SearchPanel


class OlympiadWizard(QWidget):
    start_requested = pyqtSignal(str)
    back_to_menu = pyqtSignal()

    CATEGORIES = OLYMPIAD_LESSON_TREE

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        self.header = ScreenHeader("Олимпиадная подготовка", centered=True)
        lay.addWidget(self.header)

        group = QGroupBox("Выберите урок")
        g = QHBoxLayout(group)

        left = QVBoxLayout()
        tabs = QLabel("► Уровень     ► Урок")
        tabs.setStyleSheet("font-weight:bold; padding:4px;")
        left.addWidget(tabs)

        self.tree = QTreeWidget()
        setup_lesson_tree(self.tree)
        left.addWidget(self.tree)
        g.addWidget(self._wrap(left), stretch=3)

        self.search = SearchPanel(30, "по уроку:")
        self.search.edit.setPlaceholderText("Поиск...")
        self.search.edit.textChanged.connect(self._filter_tree)
        g.addWidget(self.search, stretch=1)
        lay.addWidget(group, stretch=1)

        actions = QGroupBox("Выберите действие")
        a = QHBoxLayout(actions)
        self.start_btn = GoldenActionButton("Начать обучение", start_icon(ACTION_BTN_ICON))
        self.start_btn.clicked.connect(self._confirm_start)
        self.back_btn = GoldenActionButton("Назад", door_back_icon(ACTION_BTN_ICON))
        self.back_btn.clicked.connect(self.back_to_menu.emit)
        a.addWidget(self.start_btn)
        a.addWidget(self.back_btn)
        lay.addWidget(actions)
        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def refresh_grades(self) -> None:
        populate_lesson_tree(self.tree, self.CATEGORIES)
        self._filter_tree(self.search.text())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_grades()
        self.footer.refresh()

    def _wrap(self, layout: QVBoxLayout) -> QWidget:
        w = QWidget()
        w.setLayout(layout)
        return w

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

    def _confirm_start(self) -> None:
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
                    "Олимпиадная подготовка",
                    "Урок не загружен или в нём нет задач.\n\n"
                    "Выполните экспорт из SIRS:\n"
                    "python tools/export_sirs_preschool_lessons.py",
                )
                return
            self.start_requested.emit(str(lesson_id))
