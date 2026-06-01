from __future__ import annotations

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.adaptive import is_compact_screen, scaled_dimension
from ui.constants import SERIF, SANS
from ui.icons import help_icon, menu_icon, sirs_logo
from ui.state import APP_STATE


class AdaptiveComboBox(QComboBox):
    """QComboBox с ограничением min-width на узких экранах (800×600)."""

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        if not is_compact_screen():
            return hint
        cap = scaled_dimension(420, ref=800)
        return QSize(min(hint.width(), cap), hint.height())


class ScreenHeader(QWidget):
    menu_clicked = pyqtSignal()
    help_clicked = pyqtSignal()

    def __init__(
        self, title: str, centered: bool = False, show_help: bool = True, parent=None
    ):
        super().__init__(parent)
        self._centered = centered
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)

        self.title = QLabel(title)
        self.title.setObjectName("screenTitle")
        self.title.setFont(QFont(SERIF, 22, QFont.Weight.Bold))

        self.menu_btn = QPushButton()
        self.menu_btn.setObjectName("headerMenuBtn")
        self.menu_btn.setIcon(QIcon(menu_icon().scaled(28, 28)))
        self.menu_btn.setFixedSize(34, 34)
        self.menu_btn.setFlat(True)
        self.menu_btn.clicked.connect(self.menu_clicked.emit)

        self.help_btn = QPushButton()
        self.help_btn.setObjectName("headerHelpBtn")
        self.help_btn.setIcon(QIcon(help_icon().scaled(28, 28)))
        self.help_btn.setFixedSize(34, 34)
        self.help_btn.setFlat(True)
        self.help_btn.clicked.connect(self.help_clicked.emit)
        self.help_btn.setVisible(show_help)

        self.logo = QLabel()
        self.logo.setPixmap(sirs_logo())

        if centered:
            layout.addStretch()
            layout.addWidget(self.title)
            layout.addWidget(self.menu_btn)
            layout.addStretch()
            if show_help:
                layout.addWidget(self.help_btn)
            layout.addWidget(self.logo)
        else:
            layout.addWidget(self.title)
            layout.addWidget(self.menu_btn)
            layout.addStretch()
            if show_help:
                layout.addWidget(self.help_btn)
            layout.addWidget(self.logo)


class StatusFooter(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statusFooter")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 2, 8, 2)
        self.label = QLabel(APP_STATE.status_text)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setFont(QFont(SANS, 10))
        self.label.setStyleSheet("color: white;")
        lay.addWidget(self.label)

    def refresh(self) -> None:
        self.label.setText(APP_STATE.status_text)


class GoldenActionButton(QPushButton):
    def __init__(self, text: str, icon_pm=None, parent=None):
        super().__init__(parent)
        self.setObjectName("goldenButton")
        self.setText(text)
        if icon_pm is not None:
            self.setIcon(QIcon(icon_pm))
        self.setMinimumHeight(52)
        self.setFont(QFont(SANS, 11, QFont.Weight.Bold))


class MenuButton(QPushButton):
    def __init__(self, text: str, icon_pm=None, parent=None):
        super().__init__(parent)
        self.setObjectName("menuButton")
        self.setText(f"  {text}")
        if icon_pm is not None:
            self.setIcon(QIcon(icon_pm))
        self.setMinimumHeight(44)
        self.setFont(QFont(SANS, 11))
