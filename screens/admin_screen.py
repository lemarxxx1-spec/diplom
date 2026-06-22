from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QIcon
from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QRadioButton,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.admin_stats import (
    compare_groups,
    fmt_avg,
    list_groups,
    student_stats,
)
from services.reports_export import export_admin_groups_to_docx
from services.settings import change_admin_password
from services.users import UserRecord, delete_user, load_users, update_user
from ui.adaptive import scaled_dimension
from ui.constants import GRADE_COLOR_GREEN, GRADE_COLOR_RED
from ui.icons import (
    ACTION_BTN_ICON,
    admin_gear_icon,
    back_icon,
    check_icon,
    document_icon,
    forbid_icon,
    key_icon,
    save_disk_icon,
)
from ui.styles import load_stylesheet
from ui.table_utils import lock_table_columns
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter
from ui.widgets.search_panel import SearchPanel

_NUMERIC_ROLE = Qt.ItemDataRole.UserRole + 1
_COMPARE_ALPHA = 102  # ~60% прозрачности фона


def _compare_brush(hex_color: str) -> QBrush:
    color = QColor(hex_color)
    color.setAlpha(_COMPARE_ALPHA)
    return QBrush(color)


def _table_item(
    text: str,
    *,
    value: float | None = None,
    center: bool = False,
) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    if center:
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    if value is not None:
        item.setData(_NUMERIC_ROLE, float(value))
    item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
    return item


def _prepare_admin_table(
    table: QTableWidget,
    widths: list[int | None],
    *,
    stretch_last: bool = False,
    min_height: int = 200,
) -> None:
    lock_table_columns(table, widths, stretch_last=stretch_last)
    row_h = scaled_dimension(30, ref=720)
    table.verticalHeader().setDefaultSectionSize(row_h)
    table.setMinimumHeight(scaled_dimension(min_height, ref=720))
    header = table.horizontalHeader()
    header.setMinimumHeight(scaled_dimension(32, ref=720))


def _apply_compare_colors(table: QTableWidget, numeric_cols: list[int]) -> None:
    green = _compare_brush(GRADE_COLOR_GREEN)
    red = _compare_brush(GRADE_COLOR_RED)
    for col in numeric_cols:
        cells: list[tuple[int, QTableWidgetItem, float]] = []
        for row in range(table.rowCount()):
            item = table.item(row, col)
            if item is None:
                continue
            raw = item.data(_NUMERIC_ROLE)
            if raw is None:
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                continue
            item.setBackground(QBrush())
            cells.append((row, item, value))
        if len(cells) < 2:
            continue
        values = [v for _, _, v in cells]
        max_v = max(values)
        min_v = min(values)
        if max_v == min_v:
            continue
        for _row, item, value in cells:
            if value == max_v:
                item.setBackground(green)
            elif value == min_v:
                item.setBackground(red)


class AdminUserEditDialog(QDialog):
    def __init__(self, user: UserRecord, parent=None):
        super().__init__(parent)
        self._user = user
        self.setWindowTitle("Редактирование ученика")
        self.setMinimumWidth(480)
        self.setStyleSheet(load_stylesheet())
        lay = QVBoxLayout(self)

        tabs = QTabWidget()
        main_tab = QWidget()
        main_form_box = QGroupBox("Основные данные")
        main_form = QFormLayout(main_form_box)
        main_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.last_name = QLineEdit(user.last_name)
        main_form.addRow("Фамилия", self.last_name)

        self.first_name = QLineEdit(user.first_name)
        main_form.addRow("Имя", self.first_name)

        self.group = QLineEdit(user.group)
        self.group.setPlaceholderText("Например: 1, 2, 3")
        main_form.addRow("Группа / класс", self.group)

        self.age = QSpinBox()
        self.age.setRange(3, 7)
        self.age.setValue(user.age)
        main_form.addRow("Возраст", self.age)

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
        main_form.addRow("Пол", gender_row)

        pwd_row = QHBoxLayout()
        key_lbl = QLabel()
        key_lbl.setPixmap(key_icon(22))
        key_lbl.setFixedSize(26, 26)
        pwd_row.addWidget(key_lbl)
        self.password = QLineEdit(user.password)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        pwd_row.addWidget(self.password)
        main_form.addRow("Пароль", pwd_row)

        main_tab_lay = QVBoxLayout(main_tab)
        main_tab_lay.addWidget(main_form_box)
        main_tab_lay.addStretch()
        tabs.addTab(main_tab, "Основное")

        place_tab = QWidget()
        place_box = QGroupBox("Место обучения")
        place_form = QFormLayout(place_box)
        place_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.region = QLineEdit(user.region)
        self.city = QLineEdit(user.city)
        self.district = QLineEdit(user.district)
        self.institution = QLineEdit(user.institution)
        place_form.addRow("Регион", self.region)
        place_form.addRow("Город / село", self.city)
        place_form.addRow("Район", self.district)
        place_form.addRow("Учреждение", self.institution)
        place_tab_lay = QVBoxLayout(place_tab)
        place_tab_lay.addWidget(place_box)
        place_tab_lay.addStretch()
        tabs.addTab(place_tab, "Место обучения")

        stats = student_stats(user)
        info = QLabel(
            f"Текущая средняя оценка: {fmt_avg(stats.overall_avg)} "
            f"(уроки: {fmt_avg(stats.lesson_avg)}, типы задач: {fmt_avg(stats.type_avg)})"
        )
        info.setWordWrap(True)
        lay.addWidget(tabs)
        lay.addWidget(info)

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
        self._user.region = self.region.text().strip()
        self._user.city = self.city.text().strip()
        self._user.district = self.district.text().strip()
        self._user.institution = self.institution.text().strip()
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

        self.tabs = QTabWidget()
        self._tab_students = 0
        self.tabs.addTab(self._build_students_tab(), "Ученики")
        self.tabs.addTab(self._build_groups_tab(), "Сравнение групп")
        self._tab_password = self.tabs.count()
        self.tabs.addTab(self._build_password_tab(), "Пароль")
        lay.addWidget(self.tabs, stretch=1)

        actions = QGroupBox("Выберите действие")
        row = QHBoxLayout(actions)
        self.edit_btn = GoldenActionButton("Редактировать", document_icon(32))
        self.edit_btn.clicked.connect(self._edit_user)
        self.delete_btn = GoldenActionButton("Удалить", forbid_icon(32))
        self.delete_btn.clicked.connect(self._delete_user)
        back_btn = GoldenActionButton("Назад", back_icon(32))
        back_btn.clicked.connect(self.back_requested.emit)
        row.addWidget(self.edit_btn)
        row.addWidget(self.delete_btn)
        row.addWidget(back_btn)
        lay.addWidget(actions)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)

        self._users: list[UserRecord] = []
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _build_students_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        users_box = QGroupBox("Зарегистрированные ученики")
        users_lay = QHBoxLayout(users_box)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Имя", "Фамилия", "Группа", "Возраст", "Средняя"]
        )
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        _prepare_admin_table(
            self.table,
            [140, 140, 80, 72, None],
            stretch_last=True,
            min_height=220,
        )
        users_lay.addWidget(self.table, stretch=3)

        self.search = SearchPanel(4, "По фамилии:")
        self.search.edit.setPlaceholderText("Поиск...")
        self.search.edit.textChanged.connect(self._on_search)
        users_lay.addWidget(self.search, stretch=1)
        lay.addWidget(users_box, stretch=1)
        return tab

    def _build_groups_tab(self) -> QWidget:
        tab = QWidget()
        lay = QHBoxLayout(tab)

        left = QVBoxLayout()
        pick_box = QGroupBox("Группы для сравнения")
        pick_lay = QVBoxLayout(pick_box)
        self.group_list = QListWidget()
        self.group_list.setToolTip("Отметьте одну или несколько групп")
        pick_lay.addWidget(self.group_list)

        pick_btns = QHBoxLayout()
        all_btn = GoldenActionButton("Все", check_icon(24))
        all_btn.clicked.connect(self._select_all_groups)
        none_btn = GoldenActionButton("Снять", forbid_icon(24))
        none_btn.clicked.connect(self._clear_group_selection)
        refresh_btn = GoldenActionButton("Обновить", document_icon(24))
        refresh_btn.clicked.connect(self._refresh_group_stats)
        pick_btns.addWidget(all_btn)
        pick_btns.addWidget(none_btn)
        pick_btns.addWidget(refresh_btn)
        pick_lay.addLayout(pick_btns)
        left.addWidget(pick_box)
        lay.addLayout(left, stretch=1)

        right = QVBoxLayout()
        summary_box = QGroupBox("Сводка по группам")
        summary_lay = QVBoxLayout(summary_box)
        summary_hdr = QHBoxLayout()
        summary_hdr.addStretch()
        self.word_btn = GoldenActionButton("", QIcon(save_disk_icon(ACTION_BTN_ICON)))
        self.word_btn.setToolTip("Сохранить сравнение групп в Word")
        self.word_btn.clicked.connect(self._export_groups_to_word)
        summary_hdr.addWidget(self.word_btn)
        summary_lay.addLayout(summary_hdr)
        self.group_table = QTableWidget(0, 6)
        self.group_table.setHorizontalHeaderLabels(
            [
                "Группа",
                "Учеников",
                "С оценками",
                "Ср. (уроки)",
                "Ср. (типы)",
                "Ср. общая",
            ]
        )
        self.group_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        _prepare_admin_table(
            self.group_table,
            [72, 96, 112, 112, 112, 112],
            min_height=140,
        )
        summary_lay.addWidget(self.group_table)
        right.addWidget(summary_box, stretch=1)

        detail_box = QGroupBox("Ученики выбранных групп")
        detail_lay = QVBoxLayout(detail_box)
        self.student_table = QTableWidget(0, 7)
        self.student_table.setHorizontalHeaderLabels(
            [
                "Фамилия",
                "Имя",
                "Группа",
                "Уроков",
                "Ср. уроки",
                "Ср. типы",
                "Ср. общая",
            ]
        )
        self.student_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        _prepare_admin_table(
            self.student_table,
            [120, 120, 72, 80, 100, 100, 100],
            min_height=240,
        )
        detail_lay.addWidget(self.student_table)
        right.addWidget(detail_box, stretch=2)
        lay.addLayout(right, stretch=3)
        return tab

    def _build_password_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)

        box = QGroupBox("Смена пароля администратора")
        form = QFormLayout(box)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setSpacing(12)

        def _pwd_field() -> QLineEdit:
            field = QLineEdit()
            field.setEchoMode(QLineEdit.EchoMode.Password)
            field.setMinimumWidth(scaled_dimension(280, ref=720))
            return field

        current_row = QHBoxLayout()
        key_lbl = QLabel()
        key_lbl.setPixmap(key_icon(22))
        key_lbl.setFixedSize(26, 26)
        current_row.addWidget(key_lbl)
        self.admin_pwd_current = _pwd_field()
        current_row.addWidget(self.admin_pwd_current)
        form.addRow("Текущий пароль", current_row)

        self.admin_pwd_new = _pwd_field()
        form.addRow("Новый пароль", self.admin_pwd_new)

        self.admin_pwd_confirm = _pwd_field()
        form.addRow("Повторите пароль", self.admin_pwd_confirm)

        hint = QLabel(
            "Пароль используется при входе в администрирование с экрана «Вход» "
            "и из главного меню."
        )
        hint.setWordWrap(True)
        form.addRow("", hint)

        save_row = QHBoxLayout()
        save_row.addStretch()
        save_pwd_btn = GoldenActionButton("Сохранить пароль", check_icon(32))
        save_pwd_btn.clicked.connect(self._save_admin_password)
        save_row.addWidget(save_pwd_btn)
        form.addRow("", save_row)

        lay.addWidget(box)
        lay.addStretch()
        return tab

    def _save_admin_password(self) -> None:
        current = self.admin_pwd_current.text()
        new_pwd = self.admin_pwd_new.text()
        confirm = self.admin_pwd_confirm.text()
        if not current:
            QMessageBox.warning(self, "СИРС", "Введите текущий пароль.")
            return
        if not new_pwd:
            QMessageBox.warning(self, "СИРС", "Введите новый пароль.")
            return
        if new_pwd != confirm:
            QMessageBox.warning(self, "СИРС", "Новый пароль и подтверждение не совпадают.")
            return
        ok, message = change_admin_password(current, new_pwd)
        if not ok:
            QMessageBox.warning(self, "СИРС", message)
            return
        self.admin_pwd_current.clear()
        self.admin_pwd_new.clear()
        self.admin_pwd_confirm.clear()
        QMessageBox.information(self, "СИРС", "Пароль администратора изменён.")

    def refresh(self) -> None:
        self._users = load_users()
        self._fill_students_table()
        self._reload_group_list()
        self._refresh_group_stats()
        self.footer.refresh()

    def _fill_students_table(self) -> None:
        self.table.setRowCount(0)
        for i, user in enumerate(self._users):
            stats = student_stats(user)
            self.table.insertRow(i)
            values = (
                user.first_name,
                user.last_name,
                user.group,
                str(user.age),
                fmt_avg(stats.overall_avg),
            )
            for col, text in enumerate(values):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table.setItem(i, col, item)
        self.search.set_count(len(self._users))
        self._on_search(self.search.text())

    def _reload_group_list(self) -> None:
        self.group_list.clear()
        for group in list_groups(self._users):
            item = QListWidgetItem(f"Группа {group}")
            item.setData(Qt.ItemDataRole.UserRole, group)
            item.setFlags(
                item.flags()
                | Qt.ItemFlag.ItemIsUserCheckable
                | Qt.ItemFlag.ItemIsEnabled
            )
            item.setCheckState(Qt.CheckState.Checked)
            self.group_list.addItem(item)

    def _selected_groups(self) -> list[str]:
        groups: list[str] = []
        for i in range(self.group_list.count()):
            item = self.group_list.item(i)
            if item and item.checkState() == Qt.CheckState.Checked:
                groups.append(item.data(Qt.ItemDataRole.UserRole))
        return groups

    def _select_all_groups(self) -> None:
        for i in range(self.group_list.count()):
            item = self.group_list.item(i)
            if item:
                item.setCheckState(Qt.CheckState.Checked)
        self._refresh_group_stats()

    def _clear_group_selection(self) -> None:
        for i in range(self.group_list.count()):
            item = self.group_list.item(i)
            if item:
                item.setCheckState(Qt.CheckState.Unchecked)
        self._refresh_group_stats()

    def _refresh_group_stats(self) -> None:
        selected = self._selected_groups()
        stats_list = compare_groups(selected) if selected else []

        self.group_table.setRowCount(0)
        for row, gs in enumerate(stats_list):
            self.group_table.insertRow(row)
            cells = [
                _table_item(gs.group, center=True),
                _table_item(
                    str(gs.student_count),
                    value=float(gs.student_count),
                    center=True,
                ),
                _table_item(
                    str(gs.graded_count),
                    value=float(gs.graded_count),
                    center=True,
                ),
                _table_item(
                    fmt_avg(gs.lesson_avg),
                    value=gs.lesson_avg,
                    center=True,
                ),
                _table_item(
                    fmt_avg(gs.type_avg),
                    value=gs.type_avg,
                    center=True,
                ),
                _table_item(
                    fmt_avg(gs.overall_avg),
                    value=gs.overall_avg,
                    center=True,
                ),
            ]
            for col, item in enumerate(cells):
                self.group_table.setItem(row, col, item)
        _apply_compare_colors(self.group_table, [1, 2, 3, 4, 5])

        self.student_table.setRowCount(0)
        detail_row = 0
        for gs in stats_list:
            for st in sorted(
                gs.students,
                key=lambda s: (s.user.last_name, s.user.first_name),
            ):
                self.student_table.insertRow(detail_row)
                cells = [
                    _table_item(st.user.last_name),
                    _table_item(st.user.first_name),
                    _table_item(st.user.group, center=True),
                    _table_item(
                        str(st.lesson_count),
                        value=float(st.lesson_count),
                        center=True,
                    ),
                    _table_item(
                        fmt_avg(st.lesson_avg),
                        value=st.lesson_avg,
                        center=True,
                    ),
                    _table_item(
                        fmt_avg(st.type_avg),
                        value=st.type_avg,
                        center=True,
                    ),
                    _table_item(
                        fmt_avg(st.overall_avg),
                        value=st.overall_avg,
                        center=True,
                    ),
                ]
                for col, item in enumerate(cells):
                    self.student_table.setItem(detail_row, col, item)
                detail_row += 1
        _apply_compare_colors(self.student_table, [3, 4, 5, 6])

    def _export_groups_to_word(self) -> None:
        if self.group_table.rowCount() == 0:
            QMessageBox.warning(
                self,
                "СИРС",
                "Нет данных для экспорта. Выберите группы и нажмите «Обновить».",
            )
            return
        groups_text = ", ".join(self._selected_groups()) or "—"
        export_admin_groups_to_docx(
            self,
            self.group_table,
            self.student_table,
            groups_text,
        )

    def _on_tab_changed(self, index: int) -> None:
        on_students = index == self._tab_students
        self.edit_btn.setVisible(on_students)
        self.delete_btn.setVisible(on_students)
        if index == self._tab_students + 1:
            self._refresh_group_stats()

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
        if self.tabs.currentIndex() != self._tab_students:
            return
        user = self._selected_user()
        if not user:
            QMessageBox.warning(self, "СИРС", "Выберите ученика в списке.")
            return
        dlg = AdminUserEditDialog(user, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        if update_user(dlg.edited_user()):
            QMessageBox.information(
                self,
                "СИРС",
                f"Данные ученика «{user.first_name} {user.last_name}» сохранены.",
            )
            self.refresh()
        else:
            QMessageBox.warning(self, "СИРС", "Не удалось сохранить изменения.")

    def _delete_user(self) -> None:
        if self.tabs.currentIndex() != self._tab_students:
            return
        user = self._selected_user()
        if not user:
            QMessageBox.warning(self, "СИРС", "Выберите ученика в списке.")
            return
        if len(self._users) <= 1:
            QMessageBox.warning(
                self,
                "СИРС",
                "Нельзя удалить последнего ученика в системе.",
            )
            return
        answer = QMessageBox.question(
            self,
            "СИРС",
            f"Удалить ученика «{user.first_name} {user.last_name}»?\n"
            "Его оценки и история попыток также будут удалены.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if delete_user(user.id):
            QMessageBox.information(
                self,
                "СИРС",
                f"Ученик «{user.first_name} {user.last_name}» удалён.",
            )
            self.refresh()
        else:
            QMessageBox.warning(self, "СИРС", "Не удалось удалить ученика.")
