from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from services.teacher import TeacherProfile, load_teacher, save_teacher
from ui.constants import SERIF
from ui.icons import admin_gear_icon, check_icon, door_icon
from ui.state import APP_STATE
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter


class AdminTeacherScreen(QWidget):
    """Регистрация педагога после ввода пароля администратора."""

    continue_requested = pyqtSignal()
    back_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)

        header_row = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(admin_gear_icon(36))
        icon_lbl.setFixedSize(40, 40)
        header_row.addWidget(icon_lbl)
        self.header = ScreenHeader("Администрирование", centered=True, show_help=False)
        header_row.addWidget(self.header, stretch=1)
        lay.addLayout(header_row)

        form_box = QGroupBox("Регистрация педагога")
        form = QFormLayout(form_box)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setSpacing(10)

        self.last_name = QLineEdit()
        form.addRow("Фамилия", self.last_name)

        self.first_name = QLineEdit()
        form.addRow("Имя", self.first_name)

        self.patronymic = QLineEdit()
        form.addRow("Отчество", self.patronymic)

        lay.addWidget(form_box)

        actions = QGroupBox("Выберите действие")
        row = QHBoxLayout(actions)
        cont_btn = GoldenActionButton("Продолжить", check_icon(32))
        cont_btn.clicked.connect(self._continue)
        back_btn = GoldenActionButton("Назад", door_icon(32))
        back_btn.clicked.connect(self.back_requested.emit)
        row.addWidget(cont_btn)
        row.addWidget(back_btn)
        lay.addWidget(actions)

        lay.addStretch(1)

        self.session_bar = QLabel()
        self.session_bar.setObjectName("sessionUserBar")
        self.session_bar.setFont(QFont(SERIF, 14, QFont.Weight.Bold))
        self.session_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.session_bar)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def refresh(self) -> None:
        profile = load_teacher()
        self.last_name.setText(profile.last_name)
        self.first_name.setText(profile.first_name)
        self.patronymic.setText(profile.patronymic)
        self._update_session_bar()
        self.footer.refresh()

    def _update_session_bar(self) -> None:
        if APP_STATE.logged_in and APP_STATE.session_short_name:
            self.session_bar.setText(
                f"В системе: {APP_STATE.session_short_name}"
            )
        else:
            self.session_bar.setText("В системе: никто не вошёл")

    def _continue(self) -> None:
        last = self.last_name.text().strip()
        first = self.first_name.text().strip()
        patronymic = self.patronymic.text().strip()
        if not last or not first:
            QMessageBox.warning(
                self,
                "СИРС",
                "Введите фамилию и имя педагога.",
            )
            return
        profile = TeacherProfile(
            last_name=last,
            first_name=first,
            patronymic=patronymic,
        )
        save_teacher(profile)
        self.footer.refresh()
        self.continue_requested.emit()
