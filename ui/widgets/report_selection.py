from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ui.icons import nav_arrow_icon

OLY_REPORTS = ["Полный", "Рейтинг олимпиады", "Процент решенных задач"]

SELF_REPORTS = [
    "Полный",
    "Процент решенных задач",
    "По уровням развития",
    "По норме",
    "Сравнение по норме (подробный)",
    "Сравнение по норме (краткий)",
]

DIAG_REPORTS = [
    "Полный",
    "Сравнение",
    "Процент решенных задач",
    "По уровням развития",
    "По норме",
    "Сравнение по норме (подробный)",
    "Сравнение по норме (краткий)",
]

WORK_TYPE_TITLES = {
    "olympiad": "Отчеты и диаграммы, олимпиадная подготовка",
    "self": "Отчеты и диаграммы, самостоятельная работа",
    "diag": "Отчеты и диаграммы, диагностика",
}


class ReportSelectionPanel(QWidget):
    """Блок выбора отчёта — как в оригинальном СИРС (Logic.exe)."""

    params_requested = pyqtSignal(str, str, bool)
    work_type_changed = pyqtSignal(str)
    scope_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_work_type = "diag"
        self._is_group_mode = False
        self._block_sync = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        self.scope_tabs = QTabWidget()
        self.scope_tabs.addTab(QWidget(), "Персональные")
        self.scope_tabs.addTab(QWidget(), "Групповые")
        self.scope_tabs.setToolTip("Переключение: персональные/групповые отчеты")
        self.scope_tabs.currentChanged.connect(self._on_scope_changed)
        lay.addWidget(self.scope_tabs)

        g1 = QGroupBox("По какому типу работы")
        g1_l = QHBoxLayout(g1)
        self.work_group = QButtonGroup(self)
        for i, name in enumerate(
            ["Олимпиадная подготовка", "Самостоятельная работа", "Диагностика"]
        ):
            rb = QRadioButton(name)
            rb.setToolTip("Выбор типа работы")
            if name == "Диагностика":
                rb.setChecked(True)
            self.work_group.addButton(rb, i)
            g1_l.addWidget(rb)
            rb.toggled.connect(self._on_work_type_toggled)
        lay.addWidget(g1)

        g2 = QGroupBox("Тип результатов")
        g2_l = QHBoxLayout(g2)
        self.type_group = QButtonGroup(self)
        for i, name in enumerate(["Отчет", "Диаграмма"]):
            rb = QRadioButton(name)
            rb.setToolTip("Выбор: отчет или диаграмма")
            if i == 0:
                rb.setChecked(True)
            self.type_group.addButton(rb, i)
            g2_l.addWidget(rb)
        lay.addWidget(g2)

        row = QHBoxLayout()
        row.addWidget(QLabel("Выберите отчет"))
        self.report_combo = QComboBox()
        self.report_combo.setEditable(False)
        self.report_combo.setToolTip("Список доступных отчетов")
        row.addWidget(self.report_combo, stretch=1)
        self.run_btn = QPushButton()
        self.run_btn.setIcon(QIcon(nav_arrow_icon("right", 28)))
        self.run_btn.setFixedSize(40, 40)
        self.run_btn.setObjectName("reportRunBtn")
        self.run_btn.setToolTip("Настроить параметры отчета")
        self.run_btn.clicked.connect(self._on_run_clicked)
        row.addWidget(self.run_btn)
        lay.addLayout(row)

        self.scope_label = QLabel("Режим: персональные")
        lay.addWidget(self.scope_label)

        self._update_reports()

    @property
    def is_group_mode(self) -> bool:
        return self._is_group_mode

    def work_type_id(self) -> str:
        return {0: "olympiad", 1: "self", 2: "diag"}.get(self.work_group.checkedId(), "diag")

    def set_work_type(self, work_type: str) -> None:
        mapping = {
            "olympiad": 0,
            "self": 1,
            "diag": 2,
            "diagnostic": 2,
            "диагностика": 2,
        }
        idx = mapping.get(work_type)
        if idx is None:
            return
        self._block_sync = True
        btn = self.work_group.button(idx)
        if btn is not None:
            btn.setChecked(True)
        self.current_work_type = self.work_type_id()
        self._update_reports()
        self._block_sync = False

    def set_group_mode(self, group: bool) -> None:
        self.scope_tabs.setCurrentIndex(1 if group else 0)

    def _reports_for_work(self, work_id: int) -> list[str]:
        if work_id == 0:
            return OLY_REPORTS
        if work_id == 1:
            return SELF_REPORTS
        return DIAG_REPORTS

    def _update_reports(self) -> None:
        checked = self.work_group.checkedId()
        if checked < 0:
            checked = 2
        reports = self._reports_for_work(checked)
        current = self.report_combo.currentText()
        self.report_combo.clear()
        self.report_combo.addItems(reports)
        idx = self.report_combo.findText(current)
        if idx >= 0:
            self.report_combo.setCurrentIndex(idx)
        self.current_work_type = self.work_type_id()

    def _on_work_type_toggled(self, _checked: bool) -> None:
        if self._block_sync or not self.work_group.checkedButton():
            return
        self._update_reports()
        self.work_type_changed.emit(self.work_type_id())

    def _on_scope_changed(self, index: int) -> None:
        self._is_group_mode = index == 1
        self.scope_label.setText(
            "Режим: групповые" if self._is_group_mode else "Режим: персональные"
        )
        self.scope_changed.emit(self._is_group_mode)

    def _on_run_clicked(self) -> None:
        report_name = self.report_combo.currentText().strip()
        if not report_name:
            return
        kind_is_report = self.type_group.checkedId() == 0
        self.current_work_type = self.work_type_id()
        self.params_requested.emit(self.current_work_type, report_name, kind_is_report)
