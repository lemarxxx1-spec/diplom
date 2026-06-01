from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont, QIcon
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

from ui.constants import SERIF
from ui.icons import document_icon, door_icon, nav_arrow_icon
from ui.widgets.common import GoldenActionButton, StatusFooter

DIAG_REPORTS = [
    "Полный",
    "Сравнение",
    "Процент решенных задач",
    "По уровням развития",
    "По норме",
    "Сравнение по норме (подробный)",
    "Сравнение по норме (краткий)",
]

OLY_REPORTS = ["Полный", "Рейтинг олимпиады", "Процент решенных задач"]


class ReportsScreen(QWidget):
    back_requested = pyqtSignal()
    params_requested = pyqtSignal(str, str, bool)  # work_type, report_name, kind_is_report

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_work_type = "diag"
        self._is_group_mode = False
        lay = QVBoxLayout(self)
        hdr = QHBoxLayout()
        self.title = QLabel("Отчеты и диаграммы, диагностика")
        self.title.setObjectName("screenTitle")
        self.title.setFont(QFont(SERIF, 18, QFont.Weight.Bold))
        hdr.addWidget(self.title)
        doc = QLabel()
        doc.setPixmap(document_icon(28))
        hdr.addWidget(doc)
        hdr.addStretch()
        lay.addLayout(hdr)

        self.tabs = QTabWidget()
        self.tabs.addTab(QWidget(), "Персональные")
        self.tabs.addTab(QWidget(), "Групповые")
        self.tabs.setToolTip("Переключение: персональные/групповые отчеты")
        self.tabs.currentChanged.connect(self._on_scope_changed)
        lay.addWidget(self.tabs)

        body = QVBoxLayout()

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
            rb.toggled.connect(self._update_reports)
        body.addWidget(g1)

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
        body.addWidget(g2)

        row = QHBoxLayout()
        row.addWidget(QLabel("Выберите отчет"))
        self.report_combo = QComboBox()
        self.report_combo.setEditable(False)
        self.report_combo.setToolTip("Список доступных отчетов")
        self._update_reports()
        row.addWidget(self.report_combo, stretch=1)
        run_btn = QPushButton()
        run_btn.setIcon(QIcon(nav_arrow_icon("right", 28)))
        run_btn.setFixedSize(40, 40)
        run_btn.setObjectName("reportRunBtn")
        run_btn.setToolTip("Настроить параметры отчета")
        run_btn.clicked.connect(self._on_run_clicked)
        row.addWidget(run_btn)
        body.addLayout(row)

        self.scope_label = QLabel("Режим: персональные")
        body.addWidget(self.scope_label)
        body.addStretch()

        lay.addLayout(body, stretch=1)

        back_row = QHBoxLayout()
        back_row.addStretch()
        back = GoldenActionButton("Назад", QIcon(door_icon(32)))
        back.clicked.connect(self.back_requested.emit)
        back_row.addWidget(back)
        lay.addLayout(back_row)
        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def _update_reports(self) -> None:
        checked = self.work_group.checkedId()
        reports = OLY_REPORTS if checked == 0 else DIAG_REPORTS
        self.report_combo.clear()
        self.report_combo.addItems(reports)

    def _on_run_clicked(self) -> None:
        work_id = self.work_group.checkedId()
        work_type = {0: "olympiad", 1: "self", 2: "diag"}.get(work_id, "diag")
        self.current_work_type = work_type

        kind_id = self.type_group.checkedId()
        kind_is_report = kind_id == 0

        report_name = self.report_combo.currentText().strip()
        if not report_name:
            return

        self.params_requested.emit(work_type, report_name, kind_is_report)

    def _on_scope_changed(self, index: int) -> None:
        self._is_group_mode = index == 1
        self.scope_label.setText("Режим: групповые" if self._is_group_mode else "Режим: персональные")

    def set_work_type(self, work_type: str) -> None:
        """Предустанавливает тип работы при открытии экрана «Ведомости»."""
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
        self.current_work_type = work_type
        btn = self.work_group.button(idx)
        if btn is not None:
            btn.setChecked(True)
        # Ради надёжности обновим список отчётов вручную.
        self._update_reports()
        title_map = {
            "olympiad": "Отчеты и диаграммы, олимпиадная подготовка",
            "self": "Отчеты и диаграммы, самостоятельная работа",
            "diag": "Отчеты и диаграммы, диагностика",
        }
        self.title.setText(title_map.get(work_type, title_map["diag"]))
