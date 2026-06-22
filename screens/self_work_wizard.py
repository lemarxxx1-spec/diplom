from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QMessageBox, QStackedWidget, QVBoxLayout, QWidget

from services.data_loader import load_json
from services.self_work_params import has_saved_params, load_saved_params, save_params
from services.settings import load_settings
from services.task_type_progress import get_type_grade
from tasks.self_work_loader import pool_available
from ui.constants import APP_TITLE
from ui.state import APP_STATE
from ui.dialogs import confirm_yes_no
from ui.widgets.common import ScreenHeader, StatusFooter
from ui.widgets.param_wizard import ParamWizardPage


LEVELS = [x["name"] for x in load_json("levels.json")]
TASKS = load_json("task_types_preschool.json")
COMPLEX = [x["name"] for x in load_json("complexity.json")]


class SelfWorkWizard(QWidget):
    finished = pyqtSignal()
    back_to_menu = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        self.header = ScreenHeader("Самостоятельная работа", centered=True)
        lay.addWidget(self.header)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack, stretch=1)

        self.page_level = ParamWizardPage(
            "Выберите уровень",
            ["Уровень", "Тип задач", "Сложность задач"],
            ["Оценка", "Наименование"],
            LEVELS,
            len(LEVELS),
            "по уровню:",
            mode="radio",
            wizard_steps=3,
            wizard_step_index=0,
        )
        self.page_types = ParamWizardPage(
            "Выберите тип задач",
            ["Уровень", "Тип задач", "Сложность задач"],
            ["Оценка", "Наименование", "Норма"],
            TASKS,
            len(TASKS),
            "по типу задачи:",
            mode="check",
            wizard_steps=3,
            wizard_step_index=1,
        )
        self.page_complex = ParamWizardPage(
            "Выберите сложность задач",
            ["Уровень", "Тип задач", "Сложность задач"],
            ["Оценка", "Наименование"],
            COMPLEX,
            len(COMPLEX),
            "по сложности задачи:",
            mode="check",
            next_label="Начать обучение",
            wizard_steps=3,
            wizard_step_index=2,
        )

        for p in (self.page_level, self.page_types, self.page_complex):
            self.stack.addWidget(p)

        self.page_level.set_active_tab(0, ["Уровень", "Тип задач", "Сложность задач"])
        self.page_types.set_active_tab(1, ["Уровень", "Тип задач", "Сложность задач"])
        self.page_complex.set_active_tab(2, ["Уровень", "Тип задач", "Сложность задач"])

        self.page_level.next_clicked.connect(self._level_next)
        self.page_level.back_clicked.connect(self.back_to_menu.emit)
        self.page_types.next_clicked.connect(self._types_next)
        self.page_types.back_clicked.connect(lambda: self.stack.setCurrentIndex(0))
        self.page_complex.next_clicked.connect(self._start)
        self.page_complex.back_clicked.connect(lambda: self.stack.setCurrentIndex(1))

        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def _refresh_norms(self) -> None:
        user = APP_STATE.user_name
        self.page_types.refresh_norms(lambda name: get_type_grade(user, name))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._refresh_norms()
        self.footer.refresh()

    def _prepare_level_page(self) -> None:
        self.page_level.select_names(LEVELS[:1])
        APP_STATE.level_id = 0

    def reset(self) -> None:
        APP_STATE.reset_params()
        APP_STATE.mode = "self"
        APP_STATE.level_id = 0
        self.page_level.select_names([])
        self.page_types.select_names([])
        self.page_complex.select_names([])
        self.page_level.next_btn.setEnabled(False)
        self.page_types.next_btn.setEnabled(False)
        self.page_complex.next_btn.setEnabled(True)
        self.stack.setCurrentIndex(0)
        self._prepare_level_page()
        self._refresh_norms()
        self.footer.refresh()

        if not pool_available():
            QMessageBox.warning(
                self,
                "Самостоятельная работа",
                "Задачи не загружены.\n\n"
                "Выполните в терминале из папки проекта:\n"
                "python tools/export_all_sirs_preschool.py\n\n"
                "Файл с задачами:\n"
                "data/tasks/self_work/questions.json",
            )
            return

        settings = load_settings()
        if settings.get("remember_params") and has_saved_params():
            agreed = confirm_yes_no(
                self,
                title=APP_TITLE,
                text="Восстановить отмеченные компоненты с прошлой сессии?",
            )
            if agreed:
                saved = load_saved_params()
                self.page_types.select_names(saved["task_types"])
                self.page_complex.select_names(saved["complexities"])
                APP_STATE.task_types = saved["task_types"] or list(TASKS)
                APP_STATE.complexities = saved["complexities"] or list(COMPLEX)
                self.stack.setCurrentIndex(2)
                self.page_complex.set_active_tab(
                    2, ["Уровень", "Тип задач", "Сложность задач"]
                )
            else:
                # Явно фиксируем состояние "новая сессия", чтобы не было автоперехода.
                APP_STATE.task_types = []
                APP_STATE.complexities = []
                self.stack.setCurrentIndex(0)
                return

    def _level_next(self) -> None:
        idx = self.page_level.selected_indices()
        if not idx:
            return
        APP_STATE.level_id = 0
        self.page_types.next_btn.setEnabled(True)
        self.stack.setCurrentIndex(1)
        self._refresh_norms()
        self.page_types.set_active_tab(1, ["Уровень", "Тип задач", "Сложность задач"])

    def _types_next(self) -> None:
        selected = self.page_types.selected_names()
        APP_STATE.task_types = selected or list(TASKS)
        self.stack.setCurrentIndex(2)
        self.page_complex.next_btn.setEnabled(True)
        self.page_complex.set_active_tab(2, ["Уровень", "Тип задач", "Сложность задач"])

    def _start(self) -> None:
        selected = self.page_complex.selected_names()
        APP_STATE.complexities = selected or list(COMPLEX)
        if load_settings().get("remember_params"):
            save_params(APP_STATE.task_types, APP_STATE.complexities)
        self.finished.emit()
