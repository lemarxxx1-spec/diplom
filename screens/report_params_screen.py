from __future__ import annotations

import json
import calendar
from dataclasses import dataclass
from datetime import datetime

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QRadioButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ui.icons import ACTION_BTN_ICON, nav_arrow_icon, next_icon, rocket_icon
from ui.adaptive import apply_adaptive_window, scaled_size
from ui.state import APP_STATE
from ui.widgets.common import GoldenActionButton


@dataclass
class ReportParams:
    work_type: str
    report_name: str
    kind_is_report: bool

    period_start: str
    period_end: str
    level_name: str
    address_text: str
    extra_flags: dict[str, bool]
    top_n: str
    score_limit: int


class ReportParamsDialog(QDialog):
    """Модальное окно параметров отчёта — поверх экрана с размытым фоном."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setModal(True)
        apply_adaptive_window(
            self,
            width_ratio=0.58,
            height_ratio=0.78,
            min_size=scaled_size(640, 520),
        )
        self._params: ReportParams | None = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("reportParamsTabs")
        self.tabs.setToolTip("Шаги настройки отчета")

        # 0) Период
        tab_period = QWidget()
        p_lay = QVBoxLayout(tab_period)
        p_lay.setContentsMargins(12, 18, 12, 12)
        p_lay.setSpacing(18)

        title1 = QLabel("Дата начала")
        title1.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._start = QDateEdit()
        self._start.setCalendarPopup(True)
        self._start.setDisplayFormat("dd.MM.yyyy")
        self._start.setToolTip("Выберите дату начала периода")
        today = QDate.currentDate()
        y = today.year()
        m = today.month()
        first_day = QDate(y, m, 1)
        last_day_num = calendar.monthrange(y, m)[1]
        last_day = QDate(y, m, last_day_num)

        self._start.setDate(first_day)
        self._start.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._start.setMinimumWidth(220)

        title2 = QLabel("Дата окончания")
        title2.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._end = QDateEdit()
        self._end.setCalendarPopup(True)
        self._end.setDisplayFormat("dd.MM.yyyy")
        self._end.setToolTip("Выберите дату окончания периода")
        self._end.setDate(last_day)
        self._end.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._end.setMinimumWidth(220)

        p_lay.addStretch(1)
        p_lay.addWidget(title1)
        p_lay.addWidget(self._start, alignment=Qt.AlignmentFlag.AlignHCenter)
        p_lay.addWidget(title2)
        p_lay.addWidget(self._end, alignment=Qt.AlignmentFlag.AlignHCenter)
        p_lay.addStretch(5)

        # 1) Уровень
        tab_level = QWidget()
        l_lay = QVBoxLayout(tab_level)
        l_lay.setContentsMargins(12, 12, 12, 12)
        l_lay.setSpacing(10)
        l_lay.addWidget(QLabel("Выберите уровень"))
        self._level = QComboBox()
        self._level.setToolTip("Выбор уровня")
        l_lay.addWidget(self._level)
        l_lay.addStretch(1)

        # 2) Адрес
        tab_address = QWidget()
        a_lay = QVBoxLayout(tab_address)
        a_lay.setContentsMargins(12, 12, 12, 12)
        a_lay.setSpacing(10)
        a_lay.addWidget(QLabel("Адрес (место проведения/отчёт)"))
        self._address = QLineEdit()
        self._address.setText("Новосибирская область, г. Новосибирск, р. Центральный")
        a_lay.addWidget(self._address)
        a_lay.addStretch(1)

        # 3) Дополнительно
        tab_extra = QWidget()
        e_lay = QVBoxLayout(tab_extra)
        e_lay.setContentsMargins(12, 12, 12, 12)
        e_lay.setSpacing(10)
        self._extra_avg = QCheckBox("Показывать среднюю оценку")
        self._extra_avg.setChecked(True)
        self._extra_avg.setToolTip("Добавить в отчет среднее значение оценки")
        e_lay.addWidget(self._extra_avg)
        self._extra_colors = QCheckBox("Использовать выделение цветом")
        self._extra_colors.setChecked(True)
        self._extra_colors.setToolTip("Подсвечивать результаты цветом")
        e_lay.addWidget(self._extra_colors)
        self._extra_email = QCheckBox("Отправить отчет на почту")
        self._extra_email.setChecked(False)
        self._extra_email.setToolTip("Резервная опция, пока без отправки")
        e_lay.addWidget(self._extra_email)
        self._extra_unsolved = QCheckBox("Показывать нерешенные задачи")
        self._extra_unsolved.setChecked(True)
        self._extra_unsolved.setToolTip("Включать строки с ошибками/нерешенными задачами")
        e_lay.addWidget(self._extra_unsolved)

        top_group = QGroupBox("Выводить результаты лучших из:")
        top_lay = QVBoxLayout(top_group)
        self._top_10 = QRadioButton("10")
        self._top_100 = QRadioButton("100")
        self._top_1000 = QRadioButton("1000")
        self._top_all = QRadioButton("Все")
        self._top_all.setChecked(True)
        for rb in (self._top_10, self._top_100, self._top_1000, self._top_all):
            top_lay.addWidget(rb)
        e_lay.addWidget(top_group)

        score_row = QHBoxLayout()
        self._score_enable = QRadioButton()
        self._score_enable.setChecked(True)
        self._score_limit = QLineEdit("0")
        self._score_limit.setMaximumWidth(120)
        score_row.addWidget(self._score_enable)
        score_row.addWidget(self._score_limit)
        score_row.addStretch(1)
        e_lay.addLayout(score_row)
        e_lay.addStretch(1)

        # 4) Запуск
        tab_launch = QWidget()
        x_lay = QVBoxLayout(tab_launch)
        x_lay.setContentsMargins(12, 12, 12, 12)
        x_lay.setSpacing(10)
        x_lay.addStretch(2)
        self._rocket = QLabel()
        self._rocket.setPixmap(rocket_icon(150))
        self._rocket.setAlignment(Qt.AlignmentFlag.AlignCenter)
        x_lay.addWidget(self._rocket, alignment=Qt.AlignmentFlag.AlignCenter)
        self._launch_btn = GoldenActionButton("Сформировать отчет")
        self._launch_btn.clicked.connect(self._generate_report)
        x_lay.addWidget(self._launch_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        self._launch_label = QLabel("Проверьте параметры и нажмите кнопку формирования.")
        self._launch_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        x_lay.addWidget(self._launch_label)
        x_lay.addStretch(3)

        self.tabs.addTab(tab_period, "Период")
        self.tabs.addTab(tab_level, "Уровень")
        self.tabs.addTab(tab_address, "Адрес")
        self.tabs.addTab(tab_extra, "Дополнительно")
        self.tabs.addTab(tab_launch, "Запуск")

        lay.addWidget(self.tabs, stretch=1)

        self.tabs.currentChanged.connect(self._on_tab_changed)

        control = QGroupBox("Управление")
        c_lay = QHBoxLayout(control)
        c_lay.setContentsMargins(10, 10, 10, 10)
        c_lay.setSpacing(12)

        self._back_btn = GoldenActionButton(
            "Назад", QIcon(nav_arrow_icon("left", 40))
        )
        self._next_btn = GoldenActionButton(
            "Далее", next_icon(ACTION_BTN_ICON)
        )
        self._back_btn.clicked.connect(self._on_back)
        self._next_btn.clicked.connect(self._on_next)

        c_lay.addWidget(self._back_btn)
        c_lay.addWidget(self._next_btn)

        lay.addWidget(control)

        self._fill_levels()
        self._sync_buttons()

    def _on_tab_changed(self, _idx: int) -> None:
        self._sync_buttons()
        if self.tabs.currentIndex() == self.tabs.count() - 1:
            self._update_launch_text()

    def _fill_levels(self) -> None:
        # В репозитории пока только уровень 0, но читаем из файла, чтобы не ломать.
        try:
            from pathlib import Path

            root = Path(__file__).resolve().parents[1]
            levels_path = root / "data" / "levels.json"
            levels = json.loads(levels_path.read_text(encoding="utf-8"))
        except Exception:
            levels = [{"id": 0, "name": "0 уровень (Дошкольники)"}]

        self._level.clear()
        for item in levels:
            self._level.addItem(str(item.get("name", "")))

        if self._level.count() > 0:
            self._level.setCurrentIndex(0)

    def configure(
        self,
        *,
        work_type: str,
        report_name: str,
        kind_is_report: bool,
    ) -> None:
        self._params = ReportParams(
            work_type=work_type,
            report_name=report_name,
            kind_is_report=kind_is_report,
            period_start=self._start.date().toString("dd.MM.yyyy"),
            period_end=self._end.date().toString("dd.MM.yyyy"),
            level_name=self._level.currentText(),
            address_text=self._address.text(),
            extra_flags={
                "avg_grade": self._extra_avg.isChecked(),
                "colors": self._extra_colors.isChecked(),
                "send_email": self._extra_email.isChecked(),
                "show_unsolved": self._extra_unsolved.isChecked(),
            },
            top_n="all",
            score_limit=0,
        )
        self.tabs.setCurrentIndex(0)
        self._sync_buttons()
        self._update_launch_text()

    def _sync_buttons(self) -> None:
        idx = self.tabs.currentIndex()
        last = self.tabs.count() - 1
        self._back_btn.setEnabled(idx > 0)
        self._next_btn.setText("Далее")
        self._next_btn.setEnabled(idx < last)

    def _update_launch_text(self) -> None:
        if not self._params:
            return
        self._launch_label.setText(
            "Готово к запуску.\n"
            f"Отчёт: {self._params.report_name}\n"
            f"Период: {self._params.period_start} — {self._params.period_end}"
        )

    def _on_back(self) -> None:
        if self.tabs.currentIndex() == 0:
            self.reject()
            return
        self.tabs.setCurrentIndex(self.tabs.currentIndex() - 1)
        self._sync_buttons()

    def _on_next(self) -> None:
        idx = self.tabs.currentIndex()
        last = self.tabs.count() - 1

        if idx < last:
            self.tabs.setCurrentIndex(idx + 1)
            self._sync_buttons()
            if idx + 1 == last:
                self._update_launch_text()
            return

    def _selected_top_n(self) -> str:
        if self._top_10.isChecked():
            return "10"
        if self._top_100.isChecked():
            return "100"
        if self._top_1000.isChecked():
            return "1000"
        return "all"

    def _generate_report(self) -> None:
        if self._params is None:
            return
        self._params.period_start = self._start.date().toString("dd.MM.yyyy")
        self._params.period_end = self._end.date().toString("dd.MM.yyyy")
        self._params.level_name = self._level.currentText()
        self._params.address_text = self._address.text()
        self._params.extra_flags["avg_grade"] = self._extra_avg.isChecked()
        self._params.extra_flags["colors"] = self._extra_colors.isChecked()
        self._params.extra_flags["send_email"] = self._extra_email.isChecked()
        self._params.extra_flags["show_unsolved"] = self._extra_unsolved.isChecked()
        self._params.top_n = self._selected_top_n()
        try:
            self._params.score_limit = int(self._score_limit.text().strip() or "0")
        except ValueError:
            self._params.score_limit = 0

        from services.reports_export import export_period_report_to_word

        parent = self.window() or self
        try:
            ok = export_period_report_to_word(
                parent,
                work_type=self._params.work_type,
                report_name=self._params.report_name,
                kind_is_report=self._params.kind_is_report,
                period_start=self._params.period_start,
                period_end=self._params.period_end,
                level_name=self._params.level_name,
                address_text=self._params.address_text,
                user_name=APP_STATE.user_name,
                extra_flags=self._params.extra_flags,
                top_n=self._params.top_n,
                score_limit=self._params.score_limit,
            )
        except Exception as exc:
            QMessageBox.warning(
                parent,
                "Формирование отчёта",
                f"Не удалось сформировать отчёт:\n{exc}",
            )
            return
        if ok:
            self.accept()


# Совместимость со старым именем.
ReportParamsScreen = ReportParamsDialog

