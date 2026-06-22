from __future__ import annotations

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QButtonGroup,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.users import UserRecord, load_users
from ui.adaptive import bind_screen_sections, set_expanding
from ui.constants import SERIF
from ui.icons import (
    ACTION_BTN_ICON,
    admin_gear_icon,
    exit_icon,
    eye_closed_icon,
    eye_open_icon,
    footprints_icon,
    key_icon,
    person_key_icon,
    registration_icon,
    sirs_logo,
)
from ui.state import APP_STATE
from ui.table_utils import lock_table_columns
from ui.widgets.common import GoldenActionButton, StatusFooter
from ui.widgets.search_panel import SearchPanel


class UserSelectTable(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(0, 4, parent)
        self.setHorizontalHeaderLabels(["", "Имя", "Фамилия", "Группа"])
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        lock_table_columns(self, [36, 120, 120, None])
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._users: list[UserRecord] = []
        self.cellClicked.connect(self._on_click)

    def set_users(self, users: list[UserRecord]) -> None:
        self._users = users
        self.setRowCount(0)
        for i, user in enumerate(users):
            self.insertRow(i)
            rb = QRadioButton()
            self._group.addButton(rb)
            wrap = QWidget()
            lay = QHBoxLayout(wrap)
            lay.addWidget(rb)
            lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.setContentsMargins(0, 0, 0, 0)
            self.setCellWidget(i, 0, wrap)
            for col, text in enumerate(
                (user.first_name, user.last_name, user.group), start=1
            ):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.setItem(i, col, item)
        if users:
            self._select_row(0)

    def _on_click(self, row: int, _col: int) -> None:
        self._select_row(row)

    def _select_row(self, row: int) -> None:
        if row < 0 or row >= self.rowCount():
            return
        w = self.cellWidget(row, 0)
        if w:
            for rb in w.findChildren(QRadioButton):
                rb.setChecked(True)
        self.selectRow(row)

    def selected_user(self) -> UserRecord | None:
        for row in range(self.rowCount()):
            w = self.cellWidget(row, 0)
            if not w:
                continue
            for rb in w.findChildren(QRadioButton):
                if rb.isChecked():
                    return self._users[row] if row < len(self._users) else None
        return None

    def filter_by_last_name(self, text: str) -> int:
        text = text.lower().strip()
        visible = 0
        for row in range(self.rowCount()):
            item = self.item(row, 2)
            show = not text or (item and text in item.text().lower())
            self.setRowHidden(row, not show)
            if show:
                visible += 1
        self.search_panel_set_count(visible)
        return visible

    def bind_search_panel(self, panel: SearchPanel) -> None:
        self._search_panel = panel

    def search_panel_set_count(self, n: int) -> None:
        if hasattr(self, "_search_panel"):
            self._search_panel.set_count(n)


class LoginScreen(QWidget):
    logged_in = pyqtSignal()
    registration_requested = pyqtSignal()
    admin_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)

        header_row = QHBoxLayout()
        header_row.addStretch()
        title = QLabel("Вход")
        title.setObjectName("screenTitle")
        title.setFont(QFont(SERIF, 22, QFont.Weight.Bold))
        header_row.addWidget(title)
        person_pm = person_key_icon(48)
        person_lbl = QLabel()
        person_lbl.setObjectName("headerIcon")
        person_lbl.setPixmap(person_pm)
        person_lbl.setFixedSize(person_pm.size())
        person_lbl.setScaledContents(False)
        header_row.addWidget(person_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
        header_row.addStretch()
        logo = QLabel()
        logo.setObjectName("headerLogo")
        logo.setPixmap(sirs_logo())
        header_row.addWidget(logo)
        lay.addLayout(header_row)

        group = QGroupBox("Выберите себя в списке")
        group.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        g = QHBoxLayout(group)

        self.table = UserSelectTable()
        self.table.setMinimumHeight(160)
        g.addWidget(self.table, stretch=3)

        self.search = SearchPanel(4, "По фамилии:")
        self.search.edit.setPlaceholderText("Поиск...")
        self.search.edit.textChanged.connect(self._on_search)
        self.table.bind_search_panel(self.search)
        g.addWidget(self.search, stretch=1)
        lay.addWidget(group, stretch=1)

        pwd_group = QGroupBox("Введите пароль")
        pwd_lay = QHBoxLayout(pwd_group)
        key_lbl = QLabel()
        key_lbl.setObjectName("pwdKeyIcon")
        key_pm = key_icon(40)
        key_lbl.setPixmap(key_pm)
        key_lbl.setFixedSize(key_pm.size())
        pwd_lay.addWidget(key_lbl)
        self.pwd = QLineEdit()
        self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd.returnPressed.connect(self._login)
        pwd_lay.addWidget(self.pwd)
        self._pwd_visible = False
        self.pwd_toggle = QPushButton()
        self.pwd_toggle.setObjectName("eyeBtn")
        self.pwd_toggle.setFlat(True)
        self.pwd_toggle.setToolTip("Показать пароль")
        self.pwd_toggle.setFixedSize(34, 34)
        self.pwd_toggle.setIcon(QIcon(eye_closed_icon(28)))
        self.pwd_toggle.setIconSize(QSize(28, 28))
        self.pwd_toggle.clicked.connect(self._toggle_password_visibility)
        pwd_lay.addWidget(self.pwd_toggle)
        lay.addWidget(pwd_group)

        actions = QGroupBox("Выберите действие")
        grid = QGridLayout(actions)
        grid.setSpacing(8)

        self.start_btn = GoldenActionButton("Начать занятие", footprints_icon(ACTION_BTN_ICON))
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self._login)
        self.pwd.textChanged.connect(self._update_start)

        admin_btn = GoldenActionButton("Администрирование", admin_gear_icon(ACTION_BTN_ICON))
        admin_btn.clicked.connect(self.admin_requested.emit)

        reg_btn = GoldenActionButton("Регистрация", registration_icon(ACTION_BTN_ICON))
        reg_btn.clicked.connect(self.registration_requested.emit)

        exit_btn = GoldenActionButton("Выход", exit_icon(ACTION_BTN_ICON))
        exit_btn.clicked.connect(self._exit_app)

        grid.addWidget(self.start_btn, 0, 0)
        grid.addWidget(admin_btn, 0, 1)
        grid.addWidget(reg_btn, 1, 0)
        grid.addWidget(exit_btn, 1, 1)
        lay.addWidget(actions)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)
        bind_screen_sections(
            lay,
            header_indices=(0,),
            body_indices=(1,),
            footer_indices=(2, 3, 4),
        )
        set_expanding(group)
        self.reload_users()

    def reload_users(self) -> None:
        users = load_users()
        self.table.set_users(users)
        self.search.set_count(len(users))
        self._on_search(self.search.text())

    def reset(self) -> None:
        self.pwd.clear()
        self._set_password_visible(False)
        self.reload_users()
        self._update_start()
        self.footer.refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.reload_users()
        self.pwd.clear()
        self._set_password_visible(False)
        self._update_start()
        self.footer.refresh()

    def _set_password_visible(self, visible: bool) -> None:
        self._pwd_visible = visible
        self.pwd.setEchoMode(
            QLineEdit.EchoMode.Normal
            if visible
            else QLineEdit.EchoMode.Password
        )
        self.pwd_toggle.setIcon(
            QIcon(eye_open_icon(28) if visible else eye_closed_icon(28))
        )
        self.pwd_toggle.setToolTip(
            "Скрыть пароль" if visible else "Показать пароль"
        )

    def _toggle_password_visibility(self) -> None:
        self._set_password_visible(not self._pwd_visible)

    def _on_search(self, text: str) -> None:
        self.table.filter_by_last_name(text)

    def _update_start(self) -> None:
        self.start_btn.setEnabled(bool(self.pwd.text().strip()))

    def _exit_app(self) -> None:
        w = self.window()
        if w:
            w.close()

    def _login(self) -> None:
        user = self.table.selected_user()
        if not user:
            QMessageBox.warning(self, "СИРС", "Выберите пользователя в списке.")
            return
        if self.pwd.text().strip() != user.password:
            QMessageBox.warning(self, "СИРС", "Неверный пароль.")
            return
        APP_STATE.logged_in = True
        APP_STATE.user_name = user.first_name
        APP_STATE.user_last_name = user.last_name
        APP_STATE.user_patronymic = user.patronymic
        APP_STATE.user_group = user.group
        APP_STATE.user_age = user.age
        APP_STATE.user_status = "Дошкольник"
        self.footer.refresh()
        self.logged_in.emit()
