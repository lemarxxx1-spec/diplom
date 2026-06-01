from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ui.constants import SANS
from ui.icons import nav_arrow_icon


class WizardSidebar(QWidget):
    """Боковая панель шагов мастера, как в оригинальном СИРС."""

    def __init__(self, step_count: int, parent=None):
        super().__init__(parent)
        self.setFixedWidth(48)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 8, 4, 8)
        lay.setSpacing(6)

        arrow = QLabel()
        arrow.setPixmap(nav_arrow_icon("left", 32))
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(arrow)

        self._steps: list[QLabel] = []
        for i in range(1, step_count + 1):
            lbl = QLabel(str(i))
            lbl.setFixedSize(28, 28)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(QFont(SANS, 11, QFont.Weight.Bold))
            self._steps.append(lbl)
            lay.addWidget(lbl, alignment=Qt.AlignmentFlag.AlignHCenter)

        lay.addStretch()
        self.set_active(0)

    def set_active(self, index: int) -> None:
        for i, lbl in enumerate(self._steps):
            if i == index:
                lbl.setStyleSheet(
                    "background:#8B7A3A; color:white; border:1px solid #6B5A2E;"
                    "border-radius:14px;"
                )
            else:
                lbl.setStyleSheet(
                    "background:#E6D5A7; color:black; border:1px solid #6B5A2E;"
                    "border-radius:14px;"
                )
