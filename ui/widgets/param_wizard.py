from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.norms import NormColumnDelegate, style_norm_item
from ui.icons import ACTION_BTN_ICON, door_back_icon, next_icon, start_icon
from ui.widgets.common import GoldenActionButton
from ui.widgets.search_panel import SearchPanel
from ui.widgets.wizard_sidebar import WizardSidebar
from ui.table_utils import lock_table_columns


class SelectionTable(QTableWidget):
    def __init__(self, columns: list[str], mode: str = "radio", parent=None):
        super().__init__(0, len(columns), parent)
        self.setHorizontalHeaderLabels(columns)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)
        self.mode = mode
        self._group = QButtonGroup(self)
        self._group.setExclusive(mode == "radio")
        self._rows: list[str] = []
        self.cellClicked.connect(self._on_click)

    def set_items(self, items: list[str]) -> None:
        self.setRowCount(0)
        self._rows = items
        for i, name in enumerate(items):
            self.insertRow(i)
            if self.mode == "radio":
                rb = QRadioButton()
                self._group.addButton(rb)
                self.setCellWidget(i, 0, self._wrap(rb))
            else:
                cb = QCheckBox()
                self.setCellWidget(i, 0, self._wrap(cb))
            item = QTableWidgetItem(f"{i + 1}. {name}")
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.setItem(i, 1, item)
            if self.columnCount() > 2:
                norm_item = QTableWidgetItem("")
                norm_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.setItem(i, 2, norm_item)

    def set_norm_grade(self, row: int, grade: int | None) -> None:
        if self.columnCount() <= 2 or row < 0 or row >= self.rowCount():
            return
        item = self.item(row, 2)
        if item is None:
            item = QTableWidgetItem("")
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.setItem(row, 2, item)
        style_norm_item(item, grade)

    def _wrap(self, w):
        from PyQt6.QtWidgets import QWidget as W

        box = W()
        lay = QHBoxLayout(box)
        lay.addWidget(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setContentsMargins(0, 0, 0, 0)
        return box

    def _on_click(self, row: int, _col: int) -> None:
        w = self.cellWidget(row, 0)
        if not w:
            return
        for child in w.findChildren(QRadioButton):
            child.setChecked(True)
        for child in w.findChildren(QCheckBox):
            child.setChecked(not child.isChecked())

    def selected_indices(self) -> list[int]:
        result = []
        for row in range(self.rowCount()):
            w = self.cellWidget(row, 0)
            if not w:
                continue
            for child in w.findChildren(QRadioButton):
                if child.isChecked():
                    result.append(row)
            for child in w.findChildren(QCheckBox):
                if child.isChecked():
                    result.append(row)
        return result

    def filter_text(self, text: str) -> int:
        text = text.lower()
        visible = 0
        for row in range(self.rowCount()):
            item = self.item(row, 1)
            show = not text or text in item.text().lower()
            self.setRowHidden(row, not show)
            if show:
                visible += 1
        return visible


class ParamWizardPage(QWidget):
    next_clicked = pyqtSignal()
    back_clicked = pyqtSignal()
    selection_changed = pyqtSignal()

    def __init__(
        self,
        group_title: str,
        tab_labels: list[str],
        table_columns: list[str],
        items: list[str],
        search_count: int,
        search_suffix: str,
        mode: str = "radio",
        next_label: str = "Далее",
        extra_buttons: list[tuple[str, str]] | None = None,
        wizard_steps: int = 0,
        wizard_step_index: int = 0,
        parent=None,
    ):
        super().__init__(parent)
        self._items = items
        self._next_label = next_label

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        if wizard_steps > 0:
            self.sidebar = WizardSidebar(wizard_steps)
            self.sidebar.set_active(wizard_step_index)
            root.addWidget(self.sidebar)

        content = QVBoxLayout()
        group = QGroupBox(group_title)
        g_lay = QVBoxLayout(group)

        self.tabs_label = QLabel(" | ".join(f"[{t}]" for t in tab_labels))
        self.tabs_label.setObjectName("wizardTabs")
        g_lay.addWidget(self.tabs_label)

        body = QHBoxLayout()
        self.table = SelectionTable(table_columns, mode=mode)
        self.table.set_items(items)
        widths = [52, None] if len(table_columns) == 2 else [52, None, 200]
        lock_table_columns(self.table, widths[: len(table_columns)])
        if len(table_columns) > 2 and "Норма" in table_columns:
            norm_col = table_columns.index("Норма")
            self.table.setItemDelegateForColumn(norm_col, NormColumnDelegate(self.table))
        self.table.cellClicked.connect(lambda *_: self._update_next())
        body.addWidget(self.table, stretch=3)

        self.search = SearchPanel(search_count, search_suffix)
        self.search.edit.textChanged.connect(self._filter)
        body.addWidget(self.search, stretch=1)
        g_lay.addLayout(body)
        content.addWidget(group)

        actions = QGroupBox("Выберите действие")
        a_lay = QHBoxLayout(actions)
        action_icon = (
            start_icon(ACTION_BTN_ICON)
            if next_label.startswith("Начать")
            else next_icon(ACTION_BTN_ICON)
        )
        self.next_btn = GoldenActionButton(next_label, action_icon)
        self.next_btn.setEnabled(False)
        self.next_btn.clicked.connect(self.next_clicked.emit)
        a_lay.addWidget(self.next_btn)

        self.extra_btns: dict[str, QPushButton] = {}
        if extra_buttons:
            for key, label in extra_buttons:
                btn = GoldenActionButton(label)
                btn.clicked.connect(lambda _=False, k=key: self._extra(k))
                self.extra_btns[key] = btn
                a_lay.addWidget(btn)

        self.back_btn = GoldenActionButton("Назад", door_back_icon(ACTION_BTN_ICON))
        self.back_btn.clicked.connect(self.back_clicked.emit)
        a_lay.addWidget(self.back_btn)
        content.addWidget(actions)
        root.addLayout(content, stretch=1)

        self._extra_handler = None

    def _extra(self, key: str) -> None:
        if self._extra_handler:
            self._extra_handler(key)

    def set_extra_handler(self, fn) -> None:
        self._extra_handler = fn

    def set_active_tab(self, index: int, labels: list[str]) -> None:
        styled = []
        for i, lb in enumerate(labels):
            styled.append(f"► {lb}" if i == index else lb)
        self.tabs_label.setText("   ".join(styled))
        if hasattr(self, "sidebar"):
            self.sidebar.set_active(index)

    def _filter(self, text: str) -> None:
        n = self.table.filter_text(text)
        suffix = self.search.title.text().split(")", 1)[-1]
        self.search.title.setText(f"Поиск ({n}){suffix}")

    def _update_next(self) -> None:
        self.next_btn.setEnabled(bool(self.table.selected_indices()))
        self.selection_changed.emit()

    def selected_indices(self) -> list[int]:
        return self.table.selected_indices()

    def selected_names(self) -> list[str]:
        idx = self.selected_indices()
        return [self._items[i] for i in idx]

    def refresh_norms(self, grade_for_item) -> None:
        if self.table.columnCount() <= 2:
            return
        for row, name in enumerate(self._items):
            self.table.set_norm_grade(row, grade_for_item(name))

    def select_names(self, names: list[str]) -> None:
        wanted = set(names)
        for row in range(self.table.rowCount()):
            w = self.table.cellWidget(row, 0)
            if not w:
                continue
            item = self.table.item(row, 1)
            name = item.text().split(". ", 1)[-1] if item else ""
            checked = name in wanted
            for child in w.findChildren(QRadioButton):
                child.setChecked(checked)
            for child in w.findChildren(QCheckBox):
                child.setChecked(checked)
        self._update_next()
