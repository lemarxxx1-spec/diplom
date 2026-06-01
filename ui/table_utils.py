from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHeaderView, QTableWidget, QTreeWidget

from ui.adaptive import is_compact_screen, scaled_column_widths


def lock_table_columns(
    table: QTableWidget,
    widths: list[int | None],
    *,
    stretch_last: bool = False,
) -> None:
    header = table.horizontalHeader()
    header.setSectionsMovable(False)
    header.setSectionsClickable(False)
    header.setHighlightSections(False)
    widths = scaled_column_widths(widths)
    for col, width in enumerate(widths):
        if width is None or (stretch_last and col == len(widths) - 1):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        else:
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(col, width)
    table.verticalHeader().setVisible(False)
    table.setWordWrap(False)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    if is_compact_screen():
        table.setMinimumWidth(0)
        header.setMinimumSectionSize(24)


def lock_tree_columns(
    tree: QTreeWidget,
    widths: list[int | None],
) -> None:
    header = tree.header()
    header.setSectionsMovable(False)
    header.setSectionsClickable(False)
    header.setHighlightSections(False)
    for col, width in enumerate(widths):
        if width is None:
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        else:
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            tree.setColumnWidth(col, width)
    tree.setRootIsDecorated(True)
    tree.setAlternatingRowColors(False)
