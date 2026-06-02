from __future__ import annotations

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QFont, QIcon, QColor
from PyQt6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from screens.animal_grade_dialog import AnimalGradeDialog
from services.olympiad_history import load_attempts
from services.reports_export import export_olympiad_results_to_docx
from services.session import (
    get_session,
    olympiad_efficiency,
    olympiad_grade,
    session_correct_pct,
)
from ui.adaptive import action_group_box, bind_screen_sections, scaled_dimension, set_expanding
from ui.constants import SERIF, SANS, grade_color
from ui.table_utils import lock_table_columns
from ui.icons import ACTION_BTN_ICON, animal_grade_icon, document_icon, next_icon, save_disk_icon
from ui.state import APP_STATE
from ui.widgets.common import GoldenActionButton, StatusFooter


def _fmt_time(sec: int) -> str:
    h, rem = divmod(max(0, sec), 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}"


class OlympiadResultsScreen(QWidget):
    back_requested = pyqtSignal()
    reports_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        hdr = QHBoxLayout()
        title = QLabel("Результаты по Олимпиадной подготовке")
        title.setObjectName("screenTitle")
        title.setFont(QFont(SERIF, scaled_dimension(20, ref=720), QFont.Weight.Bold))
        title.setWordWrap(True)
        title.setMinimumWidth(0)
        set_expanding(title, horizontal=True, vertical=False)
        hdr.addWidget(title)
        doc = QLabel()
        doc.setPixmap(document_icon(28))
        hdr.addWidget(doc)
        hdr.addStretch()
        lay.addLayout(hdr)

        self.info = QLabel()
        self.info.setFont(QFont(SANS, 10))
        lay.addWidget(self.info)

        self.tabs = QTabWidget()

        main_tab = QWidget()
        main_lay = QVBoxLayout(main_tab)
        self.main_table = QTableWidget(0, 2)
        self.main_table.setHorizontalHeaderLabels(["Параметры", "Итоги"])
        lock_table_columns(self.main_table, [220, None])
        main_lay.addWidget(self.main_table)
        self.tabs.addTab(main_tab, "Основное")

        detail_tab = QWidget()
        detail_lay = QVBoxLayout(detail_tab)
        self.detail_table = QTableWidget(0, 5)
        self.detail_table.setHorizontalHeaderLabels(
            ["Задача №", "Сложность", "Тип", "Время решения", "Правильно"]
        )
        lock_table_columns(self.detail_table, [70, 120, None, 118, 80], stretch_last=False)
        detail_lay.addWidget(self.detail_table)
        self.tabs.addTab(detail_tab, "Подробнее")

        history_tab = QWidget()
        history_lay = QVBoxLayout(history_tab)
        self.history_table = QTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels(
            [
                "№",
                "Дата",
                "Оценка",
                "Правильность (%)",
                "Время решения",
                "Эффективность",
            ]
        )
        lock_table_columns(
            self.history_table,
            [40, 158, 80, 140, 118, None],
            stretch_last=True,
        )
        history_lay.addWidget(self.history_table)
        self.tabs.addTab(history_tab, "Прошлые попытки")

        lay.addWidget(self.tabs, stretch=1)

        animal_btn = GoldenActionButton("Оценка животными", QIcon(animal_grade_icon()))
        animal_btn.clicked.connect(self._show_animal_grade)
        reports_btn = GoldenActionButton("Ведомости", QIcon(document_icon(ACTION_BTN_ICON)))
        reports_btn.clicked.connect(self.reports_requested.emit)
        save_btn = GoldenActionButton("", QIcon(save_disk_icon()))
        save_btn.setToolTip("Сохранить ведомость в Word")
        save_btn.clicked.connect(self._save_to_word)
        nxt = GoldenActionButton("Далее", next_icon(ACTION_BTN_ICON))
        nxt.clicked.connect(self.back_requested.emit)
        lay.addWidget(
            action_group_box(
                "Управление результатами",
                [
                    reports_btn,
                    animal_btn,
                    save_btn,
                    nxt,
                ],
            )
        )
        self.footer = StatusFooter()
        lay.addWidget(self.footer)
        set_expanding(self.tabs)
        bind_screen_sections(
            lay,
            header_indices=(0, 1),
            body_indices=(2,),
            footer_indices=(3, 4),
        )

    def _show_animal_grade(self) -> None:
        session = get_session()
        grade = olympiad_grade(session) if session else 2
        AnimalGradeDialog(grade, self).exec()

    def refresh(self) -> None:
        self.info.setText(
            f"{APP_STATE.user_name}, Дошкольник ({APP_STATE.user_age})\n"
            "Новосибирская область, г. Новосибирск, р. Центральный\n"
            "ВКИ, 3"
        )
        self.footer.refresh()
        session = get_session()
        self._fill_main(session)
        self._fill_details(session)
        self._fill_history()
        if session and session.answers:
            self.tabs.setCurrentIndex(0)

    def _fill_main(self, session) -> None:
        self.main_table.setRowCount(0)
        if not session:
            return

        total = len(session.answers)
        correct = session.score
        wrong = total - correct
        pct = session_correct_pct(session)
        grade = olympiad_grade(session)
        time_str = _fmt_time(session.total_time_sec)

        rows = [
            ("Ученик", APP_STATE.user_name),
            ("Группа / класс", str(APP_STATE.user_age)),
            ("Общее время выполнения", time_str),
            ("Выполнено верно", f"{correct} / {total}, ({pct}%)"),
            ("Выполнено неверно", f"{wrong} / {total}, ({100 - pct if total else 0}%)"),
            ("Эффективность по данному баллу", olympiad_efficiency(session)),
            ("Оценка", str(grade)),
        ]
        for param, value in rows:
            row = self.main_table.rowCount()
            self.main_table.insertRow(row)
            self.main_table.setItem(row, 0, QTableWidgetItem(param))
            item = QTableWidgetItem(value)
            if param == "Оценка":
                item.setFont(QFont(SANS, 12, QFont.Weight.Bold))
                item.setForeground(QColor(grade_color(grade)))
            self.main_table.setItem(row, 1, item)
        self.main_table.selectRow(0)

    def _fill_details(self, session) -> None:
        self.detail_table.setRowCount(0)
        if not session:
            return

        for ans in session.answers:
            row = self.detail_table.rowCount()
            self.detail_table.insertRow(row)
            self.detail_table.setItem(row, 0, QTableWidgetItem(str(ans.task_id)))
            self.detail_table.setItem(row, 1, QTableWidgetItem(ans.complexity))
            self.detail_table.setItem(row, 2, QTableWidgetItem(ans.task_type))
            self.detail_table.setItem(row, 3, QTableWidgetItem(_fmt_time(ans.time_sec)))
            mark = QTableWidgetItem("+" if ans.is_correct else "-")
            mark.setFont(QFont(SANS, 12, QFont.Weight.Bold))
            mark.setForeground(QColor("#228B22" if ans.is_correct else "#CC0000"))
            mark.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.detail_table.setItem(row, 4, mark)

        if self.detail_table.rowCount():
            self.detail_table.selectRow(0)

    def _fill_history(self) -> None:
        self.history_table.setRowCount(0)
        attempts = load_attempts(APP_STATE.user_name)
        for idx, attempt in enumerate(attempts, start=1):
            row = self.history_table.rowCount()
            self.history_table.insertRow(row)
            self.history_table.setItem(row, 0, QTableWidgetItem(str(idx)))
            self.history_table.setItem(row, 1, QTableWidgetItem(attempt.get("started_at", "")))
            grade_item = QTableWidgetItem(str(attempt.get("grade", "")))
            grade_val = int(attempt.get("grade", 2) or 2)
            grade_item.setForeground(QColor(grade_color(grade_val)))
            grade_item.setFont(QFont(SANS, 10, QFont.Weight.Bold))
            self.history_table.setItem(row, 2, grade_item)
            self.history_table.setItem(
                row, 3, QTableWidgetItem(str(attempt.get("correct_pct", 0)))
            )
            self.history_table.setItem(
                row,
                4,
                QTableWidgetItem(_fmt_time(int(attempt.get("total_time_sec", 0)))),
            )
            self.history_table.setItem(
                row, 5, QTableWidgetItem(str(attempt.get("efficiency", "0")))
            )

        if self.history_table.rowCount():
            self.history_table.selectRow(0)

    def _save_to_word(self) -> None:
        """Экспорт олимпиадных результатов в Word через кнопку с дискетой."""
        export_olympiad_results_to_docx(
            self,
            self.main_table,
            self.detail_table,
            self.info.text(),
        )
