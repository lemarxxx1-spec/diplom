from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget


class BlurOverlay(QWidget):
    """Затемнение фона под модальным окном — как в оригинальном СИРС."""

    def __init__(self, target: QWidget, parent: QWidget | None = None):
        super().__init__(parent or target.window())
        self._target = target
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setStyleSheet("background: rgba(255, 248, 220, 0.45);")

    def refresh(self) -> None:
        parent = self.parentWidget()
        if parent is not None:
            self.setGeometry(parent.rect())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
        self.raise_()
