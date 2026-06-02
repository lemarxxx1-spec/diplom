from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.icons import magnifier_icon


class SearchPanel(QWidget):
    cleared = pyqtSignal()

    def __init__(self, count: int, label_suffix: str, parent=None):
        super().__init__(parent)
        self._count = count
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        self.title = QLabel(f"Поиск ({count}) {label_suffix}")
        self.title.setWordWrap(True)
        lay.addWidget(self.title)

        row = QHBoxLayout()
        self.edit = QLineEdit()
        row.addWidget(self.edit)
        clear_btn = QPushButton("🧹")
        clear_btn.setFixedWidth(32)
        clear_btn.setFlat(True)
        clear_btn.clicked.connect(self._clear)
        row.addWidget(clear_btn)
        lay.addLayout(row)

        mag = QLabel()
        mag.setObjectName("searchIcon")
        mag.setPixmap(magnifier_icon(100, 100))
        mag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(mag)
        lay.addStretch()

    def _clear(self) -> None:
        self.edit.clear()
        self.cleared.emit()

    def text(self) -> str:
        return self.edit.text().strip()

    def set_count(self, n: int) -> None:
        suffix = self.title.text().split(")", 1)[-1]
        self.title.setText(f"Поиск ({n}){suffix}")
