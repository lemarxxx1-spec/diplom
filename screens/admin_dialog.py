from __future__ import annotations

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from services.settings import load_settings
from ui.icons import check_icon, forbid_icon, key_icon
from ui.constants import APP_TITLE
from ui.styles import load_stylesheet
from ui.widgets.common import GoldenActionButton


class AdminDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_TITLE} (Администрирование)")
        self.setMinimumWidth(520)
        self.setStyleSheet(load_stylesheet())
        lay = QVBoxLayout(self)

        pwd_g = QGroupBox("Введите пароль")
        pwd_l = QHBoxLayout(pwd_g)
        key_lbl = QLabel()
        key_lbl.setPixmap(key_icon(24))
        key_lbl.setFixedSize(28, 28)
        pwd_l.addWidget(key_lbl)
        self.pwd = QLineEdit()
        self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        pwd_l.addWidget(self.pwd)
        lay.addWidget(pwd_g)

        act = QGroupBox("Выберите действие")
        a = QHBoxLayout(act)
        self.ok = GoldenActionButton("Войти", QIcon(check_icon(32)))
        self.ok.setEnabled(False)
        self.pwd.textChanged.connect(lambda t: self.ok.setEnabled(bool(t.strip())))
        self.ok.clicked.connect(self.accept)
        cancel = GoldenActionButton("Отмена", QIcon(forbid_icon(32)))
        cancel.clicked.connect(self.reject)
        a.addWidget(self.ok)
        a.addWidget(cancel)
        lay.addWidget(act)

    def check_password(self) -> bool:
        return self.pwd.text() == load_settings()["admin_password"]
