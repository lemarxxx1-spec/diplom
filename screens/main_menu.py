from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ui.adaptive import bind_three_row_screen, scaled_size, set_expanding
from ui.assets import image_path
from ui.icons import (
    exit_menu_icon,
    grades_menu_icon,
    star_menu_icon,
)
from ui.widgets.common import MenuButton, ScreenHeader, StatusFooter


class MainMenuScreen(QWidget):
    navigate = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        self.header = ScreenHeader("Главное меню", show_help=False)
        self.header.menu_clicked.connect(lambda: self.navigate.emit("admin"))
        lay.addWidget(self.header)

        frame = QFrame()
        frame.setObjectName("mainMenuFrame")
        frame.setFrameShape(QFrame.Shape.NoFrame)
        grid = QGridLayout(frame)
        grid.setSpacing(8)
        grid.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        left.setSpacing(8)
        left.addWidget(self._photo_label("blocks.png", *scaled_size(200, 155)))
        left.addWidget(self._photo_label("girl.png", *scaled_size(200, 220)))
        left.addStretch()
        grid.addLayout(left, 0, 0)

        center = QVBoxLayout()
        center.setSpacing(4)
        for key, text, icon in [
            ("olympiad", "Олимпиадная подготовка", star_menu_icon(1)),
            ("self", "Самостоятельная работа", star_menu_icon(2)),
            ("diag", "Диагностика", star_menu_icon(3)),
            ("grades", "Мои оценки", grades_menu_icon()),
            ("exit", "Выход", exit_menu_icon()),
        ]:
            btn = MenuButton(text, QIcon(icon))
            btn.clicked.connect(lambda _=False, k=key: self.navigate.emit(k))
            center.addWidget(btn)
        grid.addLayout(center, 0, 1)

        right = QVBoxLayout()
        right.setSpacing(8)
        right.addWidget(self._photo_label("logical_thinking.png", *scaled_size(200, 155)))
        right.addWidget(self._photo_label("boy.png", *scaled_size(200, 220)))
        right.addStretch()
        grid.addLayout(right, 0, 2)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 1)
        grid.setRowStretch(0, 1)
        set_expanding(frame, horizontal=True, vertical=True)
        lay.addWidget(frame, stretch=1)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)
        bind_three_row_screen(lay, header_index=0, body_index=1, footer_index=2)

    def _photo_label(self, filename: str, width: int, height: int) -> QLabel:
        lbl = QLabel()
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setMinimumSize(width, height)
        lbl.setMaximumWidth(width)
        lbl.setStyleSheet("border:1px solid #6B5A2E; background:#E8E0C8;")
        lbl.setScaledContents(True)
        path = image_path(filename)
        if path.exists():
            lbl.setPixmap(QPixmap(str(path)))
        else:
            lbl.setText(filename)
        return lbl

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.footer.refresh()
