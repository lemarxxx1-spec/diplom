from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QRadioButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.users import UserRecord, delete_user, load_users, update_user
from ui.icons import admin_gear_icon, check_icon, document_icon, door_icon, forbid_icon, key_icon
from ui.styles import load_stylesheet
from ui.table_utils import lock_table_columns
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter
from ui.widgets.search_panel import SearchPanel


class AdminUserEditDialog(QDialog):
    def __init__(self, user: UserRecord, parent=None):
        super().__init__(parent)
        self._user = user
        self.setWindowTitle("Редактирование пользователя")
        self.setMinimumWidth(420)
        self.setStyleSheet(load_stylesheet())
        lay = QVBoxLayout(self)

        form_box = QGroupBox("Данные пользователя")
        form = QFormLayout(form_box)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.last_name = QLineEdit(user.last_name)
        form.addRow("Фамилия", self.last_name)

        self.first_name = QLineEdit(user.first_name)
        form.addRow("Имя", self.first_name)

        self.group = QLineEdit(user.group)
        form.addRow("Группа", self.group)

        self.age = QSpinBox()
        self.age.setRange(3, 7)
        self.age.setValue(user.age)
        form.addRow("Возраст", self.age)

        gender_row = QHBoxLayout()
        self.gender_m = QRadioButton("Мужской")
        self.gender_f = QRadioButton("Женский")
        if user.gender == "Женский":
            self.gender_f.setChecked(True)
        else:
            self.gender_m.setChecked(True)
        gender_row.addWidget(self.gender_m)
        gender_row.addWidget(self.gender_f)
        gender_row.addStretch()
        form.addRow("Пол", gender_row)

        pwd_row = QHBoxLayout()
        key_lbl = QLabel()
        key_lbl.setPixmap(key_icon(22))
        key_lbl.setFixedSize(26, 26)
        pwd_row.addWidget(key_lbl)
        self.password = QLineEdit(user.password)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        pwd_row.addWidget(self.password)
        form.addRow("Пароль", pwd_row)

        lay.addWidget(form_box)

        actions = QGroupBox("Выберите действие")
        row = QHBoxLayout(actions)
        save_btn = GoldenActionButton("Сохранить", check_icon(32))
        save_btn.clicked.connect(self._save)
        cancel_btn = GoldenActionButton("Отмена", forbid_icon(32))
        cancel_btn.clicked.connect(self.reject)
        row.addWidget(save_btn)
        row.addWidget(cancel_btn)
        lay.addWidget(actions)

    def _save(self) -> None:
        last = self.last_name.text().strip()
        first = self.first_name.text().strip()
        if not last or not first:
            QMessageBox.warning(self, "СИРС", "Введите фамилию и имя.")
            return
        pwd = self.password.text()
        if not pwd:
            QMessageBox.warning(self, "СИРС", "Введите пароль.")
            return
        self._user.last_name = last
        self._user.first_name = first
        self._user.group = self.group.text().strip() or "1"
        self._user.age = self.age.value()
        self._user.password = pwd
        self._user.gender = "Женский" if self.gender_f.isChecked() else "Мужской"
        self.accept()

    def edited_user(self) -> UserRecord:
        return self._user


class AdminScreen(QWidget):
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

        users_box = QGroupBox("Пользователи")
        users_lay = QHBoxLayout(users_box)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Имя", "Фамилия", "Группа", "Возраст"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        lock_table_columns(self.table, [120, 120, 80, 64])
        users_lay.addWidget(self.table, stretch=3)

        self.search = SearchPanel(4, "По фамилии:")
        self.search.edit.setPlaceholderText("Поиск...")
        self.search.edit.textChanged.connect(self._on_search)
        users_lay.addWidget(self.search, stretch=1)
        lay.addWidget(users_box, stretch=1)

        actions = QGroupBox("Выберите действие")
        row = QHBoxLayout(actions)
        self.edit_btn = GoldenActionButton("Редактировать", document_icon(32))
        self.edit_btn.clicked.connect(self._edit_user)
        self.delete_btn = GoldenActionButton("Удалить", forbid_icon(32))
        self.delete_btn.clicked.connect(self._delete_user)
        back_btn = GoldenActionButton("Назад", door_icon(32))
        back_btn.clicked.connect(self.back_requested.emit)
        row.addWidget(self.edit_btn)
        row.addWidget(self.delete_btn)
        row.addWidget(back_btn)
        lay.addWidget(actions)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)

        self._users: list[UserRecord] = []

    def refresh(self) -> None:
        self._users = load_users()
        self.table.setRowCount(0)
        for i, user in enumerate(self._users):
            self.table.insertRow(i)
            for col, text in enumerate(
                (user.first_name, user.last_name, user.group, str(user.age)),
                start=0,
            ):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table.setItem(i, col, item)
        self.search.set_count(len(self._users))
        self._on_search(self.search.text())
        self.footer.refresh()

    def _on_search(self, text: str) -> None:
        text = text.lower().strip()
        visible = 0
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 1)
            show = not text or (item and text in item.text().lower())
            self.table.setRowHidden(row, not show)
            if show:
                visible += 1
        self.search.set_count(visible)

    def _selected_user(self) -> UserRecord | None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._users):
            return None
        if self.table.isRowHidden(row):
            return None
        return self._users[row]

    def _edit_user(self) -> None:
        user = self._selected_user()
        if not user:
            QMessageBox.warning(self, "СИРС", "Выберите пользователя в списке.")
            return
        dlg = AdminUserEditDialog(user, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        if update_user(dlg.edited_user()):
            QMessageBox.information(
                self,
                "СИРС",
                f"Данные пользователя «{user.first_name} {user.last_name}» сохранены.",
            )
            self.refresh()
        else:
            QMessageBox.warning(self, "СИРС", "Не удалось сохранить изменения.")

    def _delete_user(self) -> None:
        user = self._selected_user()
        if not user:
            QMessageBox.warning(self, "СИРС", "Выберите пользователя в списке.")
            return
        if len(self._users) <= 1:
            QMessageBox.warning(
                self,
                "СИРС",
                "Нельзя удалить последнего пользователя в системе.",
            )
            return
        answer = QMessageBox.question(
            self,
            "СИРС",
            f"Удалить пользователя «{user.first_name} {user.last_name}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if delete_user(user.id):
            QMessageBox.information(
                self,
                "СИРС",
                f"Пользователь «{user.first_name} {user.last_name}» удалён.",
            )
            self.refresh()
        else:
            QMessageBox.warning(self, "СИРС", "Не удалось удалить пользователя.")
