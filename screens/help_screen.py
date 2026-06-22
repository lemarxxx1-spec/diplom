from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from services.data_loader import load_help
from ui.icons import ACTION_BTN_ICON, exit_icon
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter
from ui.widgets.search_panel import SearchPanel


class HelpScreen(QWidget):
    closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = load_help()
        lay = QVBoxLayout(self)
        lay.addWidget(ScreenHeader("Справка", centered=True))

        tabs = QTabWidget()
        concepts = QWidget()
        c_lay = QHBoxLayout(concepts)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Наименование", "Описание"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._fill(self._rows)
        c_lay.addWidget(self.table, stretch=3)

        right = QVBoxLayout()
        right.addWidget(QLabel(f"Список понятий ({len(self._rows)})"))
        srow = QHBoxLayout()
        srow.addWidget(QLabel("По наименованию:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск...")
        self.search_edit.textChanged.connect(self._filter)
        srow.addWidget(self.search_edit)
        right.addLayout(srow)
        right.addWidget(QLabel("По типу справки"))
        combo = QComboBox()
        combo.addItems(["Все"])
        right.addWidget(combo)
        sp = SearchPanel(len(self._rows), "")
        right.addWidget(sp)
        right.addStretch()
        c_lay.addLayout(right, stretch=1)

        tabs.addTab(concepts, "Понятия")
        tabs.addTab(QWidget(), "Просмотр")
        lay.addWidget(tabs, stretch=1)

        actions = QHBoxLayout()
        actions.addWidget(GoldenActionButton("Просмотреть"))
        back = GoldenActionButton("Выход", exit_icon(ACTION_BTN_ICON))
        back.clicked.connect(self.closed.emit)
        actions.addWidget(back)
        lay.addLayout(actions)
        lay.addWidget(StatusFooter())

    def _fill(self, rows: list[tuple[str, str]]) -> None:
        self.table.setRowCount(0)
        for title, desc in rows:
            i = self.table.rowCount()
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(title))
            self.table.setItem(i, 1, QTableWidgetItem(desc))

    def _filter(self, text: str) -> None:
        text = text.lower()
        if not text:
            self._fill(self._rows)
            return
        filtered = [(a, b) for a, b in self._rows if text in a.lower() or text in b.lower()]
        self._fill(filtered)
