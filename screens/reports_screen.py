from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ui.constants import SERIF
from ui.icons import document_icon, door_back_icon, ACTION_BTN_ICON
from ui.widgets.common import GoldenActionButton, StatusFooter
from ui.widgets.report_selection import ReportSelectionPanel, WORK_TYPE_TITLES


class ReportsScreen(QWidget):
    back_requested = pyqtSignal()
    params_requested = pyqtSignal(str, str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_work_type = "diag"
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

        self.report_panel = ReportSelectionPanel()
        self.report_panel.params_requested.connect(self._forward_params)
        self.report_panel.work_type_changed.connect(self._on_work_type_changed)
        lay.addWidget(self.report_panel, stretch=1)

        back_row = QHBoxLayout()
        back_row.addStretch()
        back = GoldenActionButton("Назад", door_back_icon(ACTION_BTN_ICON))
        back.clicked.connect(self.back_requested.emit)
        back_row.addWidget(back)
        lay.addLayout(back_row)
        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def _forward_params(self, work_type: str, report_name: str, kind_is_report: bool) -> None:
        self.current_work_type = work_type
        self.params_requested.emit(work_type, report_name, kind_is_report)

    def _on_work_type_changed(self, work_type: str) -> None:
        self.current_work_type = work_type
        self.title.setText(WORK_TYPE_TITLES.get(work_type, WORK_TYPE_TITLES["diag"]))

    def set_work_type(self, work_type: str) -> None:
        self.report_panel.set_work_type(work_type)
        self.current_work_type = work_type
        self.title.setText(
            WORK_TYPE_TITLES.get(work_type, "Отчеты и диаграммы, диагностика")
        )

    @property
    def _is_group_mode(self) -> bool:
        return self.report_panel.is_group_mode
