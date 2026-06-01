from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from ui.constants import SANS, SERIF
from ui.icons import door_icon
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter


class PlaceholderScreen(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, title: str = "Раздел", message: str = "", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        self.header = ScreenHeader(title, centered=True)
        lay.addWidget(self.header)

        frame = QFrame()
        frame.setObjectName("placeholderFrame")
        f_lay = QVBoxLayout(frame)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setFont(QFont(SERIF, 14))
        f_lay.addWidget(self.message)
        lay.addWidget(frame, stretch=1)

        self.back = GoldenActionButton("Назад", QIcon(door_icon(32)))
        self.back.clicked.connect(self.back_requested.emit)
        lay.addWidget(self.back)
        self.footer = StatusFooter()
        lay.addWidget(self.footer)
        self.set_content(title, message)

    def set_content(self, title: str, message: str) -> None:
        self.header.title.setText(title)
        self.message.setText(
            message
            or "Раздел доступен в полной версии СИРС.\n"
            "В данной сборке реализованы: олимпиадная подготовка,\n"
            "самостоятельная работа и диагностика (дошкольники)."
        )
        self.footer.refresh()
