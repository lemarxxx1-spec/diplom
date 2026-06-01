from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from services.geo_library import load_russian_geo
from services.users import UserRecord, add_user, next_user_id
from ui.icons import check_icon, forbid_icon, key_icon, person_key_icon
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter

REGIONS, CITIES_BY_REGION = load_russian_geo()


class RegistrationScreen(QWidget):
    registered = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)

        header_row = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(person_key_icon(36))
        icon_lbl.setFixedSize(40, 40)
        header_row.addWidget(icon_lbl)
        self.header = ScreenHeader("Регистрация", centered=True)
        header_row.addWidget(self.header, stretch=1)
        lay.addLayout(header_row)

        body = QHBoxLayout()
        main_box = QGroupBox("Основная информация")
        form = QFormLayout(main_box)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.last_name = QLineEdit()
        form.addRow("Введите фамилию", self.last_name)

        self.first_name = QLineEdit()
        self.first_name.setPlaceholderText("Имя")
        form.addRow("Введите имя", self.first_name)

        self.age = QSpinBox()
        self.age.setRange(3, 7)
        self.age.setValue(3)
        form.addRow("Введите возраст", self.age)

        gender_row = QHBoxLayout()
        self.gender_m = QRadioButton("Мужской")
        self.gender_f = QRadioButton("Женский")
        self.gender_m.setChecked(True)
        gender_row.addWidget(self.gender_m)
        gender_row.addWidget(self.gender_f)
        gender_row.addStretch()
        form.addRow("Выберите пол", gender_row)

        pwd_row = QHBoxLayout()
        key_lbl = QLabel()
        key_lbl.setPixmap(key_icon(22))
        key_lbl.setFixedSize(26, 26)
        pwd_row.addWidget(key_lbl)
        self.password = QLineEdit()
        self.password.setPlaceholderText("Пароль")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        pwd_row.addWidget(self.password)
        form.addRow("Введите пароль", pwd_row)

        pwd2_row = QHBoxLayout()
        key_lbl2 = QLabel()
        key_lbl2.setPixmap(key_icon(22))
        key_lbl2.setFixedSize(26, 26)
        pwd2_row.addWidget(key_lbl2)
        self.password2 = QLineEdit()
        self.password2.setPlaceholderText("Подтвердите пароль")
        self.password2.setEchoMode(QLineEdit.EchoMode.Password)
        pwd2_row.addWidget(self.password2)
        form.addRow("Повторите пароль", pwd2_row)

        self.stats_cb = QCheckBox("Вы согласны на отправку статистики?")
        form.addRow("", self.stats_cb)
        body.addWidget(main_box, stretch=1)

        extra_box = QGroupBox("Дополнительная информация")
        extra_form = QFormLayout(extra_box)
        extra_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.region = QComboBox()
        self.region.setEditable(True)
        self.region.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.region.addItem("")
        self.region.addItems(REGIONS)
        self._set_completer(self.region, REGIONS)
        self.region.currentTextChanged.connect(self._on_region)
        extra_form.addRow("Регион", self.region)

        self.city = QComboBox()
        self.city.setEditable(True)
        self.city.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.city.setEnabled(True)
        self.city.currentTextChanged.connect(self._on_city)
        extra_form.addRow("Город / село", self.city)

        self.district = QComboBox()
        self.district.setEditable(True)
        self.district.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.district.setEnabled(True)
        self.district.currentTextChanged.connect(self._on_district)
        extra_form.addRow("Район", self.district)

        self.institution = QComboBox()
        self.institution.setEditable(True)
        self.institution.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.institution.setEnabled(True)
        extra_form.addRow("Учреждение", self.institution)

        self.group = QComboBox()
        self.group.setEditable(True)
        self.group.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.group.setEnabled(True)
        self.group.addItems(["", "1", "2", "3"])
        extra_form.addRow("Группа / класс", self.group)
        body.addWidget(extra_box, stretch=1)
        lay.addLayout(body, stretch=1)

        actions = QGroupBox("Выберите действие")
        a = QHBoxLayout(actions)
        ok_btn = GoldenActionButton("Зарегистрироваться", check_icon(36))
        ok_btn.clicked.connect(self._register)
        cancel_btn = GoldenActionButton("Отмена", forbid_icon(36))
        cancel_btn.clicked.connect(self.cancelled.emit)
        a.addWidget(ok_btn)
        a.addWidget(cancel_btn)
        lay.addWidget(actions)

        version = QLabel("Версия 2.0.7.49 | 29.03.2024 |")
        version.setStyleSheet("color:#333; padding:2px 4px;")
        lay.addWidget(version)
        self.footer = StatusFooter()
        lay.addWidget(self.footer)

    def reset(self) -> None:
        self.last_name.clear()
        self.first_name.clear()
        self.age.setValue(3)
        self.gender_m.setChecked(True)
        self.password.clear()
        self.password2.clear()
        self.stats_cb.setChecked(False)
        self.region.setCurrentIndex(0)
        self._clear_combo(self.city)
        self._clear_combo(self.district)
        self._clear_combo(self.institution)
        self._clear_combo(self.group)
        self.footer.refresh()

    def _clear_combo(self, combo: QComboBox) -> None:
        combo.blockSignals(True)
        combo.clear()
        combo.setEnabled(True)
        combo.blockSignals(False)

    def _fill_combo(self, combo: QComboBox, items: list[str]) -> None:
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("")
        combo.addItems(items)
        combo.setEnabled(True)
        combo.blockSignals(False)
        self._set_completer(combo, items)

    def _set_completer(self, combo: QComboBox, items: list[str]) -> None:
        comp = QCompleter(items, combo)
        comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        comp.setFilterMode(Qt.MatchFlag.MatchStartsWith)
        combo.setCompleter(comp)

    def _on_region(self, region: str) -> None:
        self._clear_combo(self.city)
        self._clear_combo(self.district)
        self._clear_combo(self.institution)
        self._clear_combo(self.group)
        if region and region in CITIES_BY_REGION:
            self._fill_combo(self.city, CITIES_BY_REGION.get(region, []))
        else:
            # Общая база городов, если регион введен вручную.
            all_cities = sorted(
                {city for cities in CITIES_BY_REGION.values() for city in cities}
            )
            self._set_completer(self.city, all_cities)

    def _on_city(self, city: str) -> None:
        self._clear_combo(self.district)
        self._clear_combo(self.institution)
        self._clear_combo(self.group)
        region = self.region.currentText()
        if region and city:
            self._fill_combo(self.district, ["Центральный", "Ленинский", "Советский"])

    def _on_district(self, district: str) -> None:
        self._clear_combo(self.institution)
        self._clear_combo(self.group)
        region = self.region.currentText()
        city = self.city.currentText()
        if region and city and district:
            self._fill_combo(
                self.institution,
                ["Детский сад №1", "Детский сад №2", "Школа №1"],
            )
            self._fill_combo(self.group, ["1", "2", "3"])

    def _register(self) -> None:
        last = self.last_name.text().strip()
        first = self.first_name.text().strip()
        if not last or not first:
            QMessageBox.warning(self, "Регистрация", "Введите фамилию и имя.")
            return
        pwd = self.password.text()
        if not pwd:
            QMessageBox.warning(self, "Регистрация", "Введите пароль.")
            return
        if pwd != self.password2.text():
            QMessageBox.warning(self, "Регистрация", "Пароли не совпадают.")
            return
        group = self.group.currentText().strip() or "1"
        user = UserRecord(
            id=next_user_id(),
            first_name=first,
            last_name=last,
            group=group,
            password=pwd,
            age=self.age.value(),
            status="Дошкольник",
            gender="Мужской" if self.gender_m.isChecked() else "Женский",
            level=0,
            region=self.region.currentText().strip(),
            city=self.city.currentText().strip(),
            district=self.district.currentText().strip(),
            institution=self.institution.currentText().strip(),
        )
        add_user(user)
        QMessageBox.information(
            self,
            "СИРС-5.1 АСО Словесно-логическое мышление",
            f"Пользователь «{first} {last}» зарегистрирован.\n"
            "Теперь выберите его в списке на экране входа.",
        )
        self.registered.emit()
