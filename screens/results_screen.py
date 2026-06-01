from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from screens.animal_grade_dialog import AnimalGradeDialog
from services.reports_export import export_diag_results_to_docx
from services.session import get_session, olympiad_grade
from services.task_type_progress import get_type_grade
from ui.adaptive import action_group_box, bind_screen_sections, scaled_dimension, set_expanding
from ui.constants import SERIF
from ui.norms import NormColumnDelegate, grade_from_percent, style_norm_item
from ui.table_utils import lock_table_columns
from ui.icons import document_icon, door_icon, save_disk_icon
from ui.state import APP_STATE
from ui.widgets.common import AdaptiveComboBox, GoldenActionButton, StatusFooter


class ResultsScreen(QWidget):
    back_requested = pyqtSignal()
    reports_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        hdr = QHBoxLayout()
        title = QLabel("Результаты по Диагностике")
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
        lay.addWidget(self.info)

        tabs = QTabWidget()
        tab = QWidget()
        t_lay = QVBoxLayout(tab)
        row = QHBoxLayout()
        row.addWidget(QLabel("Компоненты:"))
        self.combo = AdaptiveComboBox()
        self.combo.addItems(
            [
                "Только отмеченные компоненты",
                "Пройденные компоненты (с учётом предыдущих)",
                "Все",
            ]
        )
        row.addWidget(self.combo, stretch=1)
        t_lay.addLayout(row)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["", "Тип задачи", "Результат", "Норма", "Цель", "Комментарий", "Балл"]
        )
        lock_table_columns(self.table, [28, None, 90, 180, 70, None, 52])
        self.table.setItemDelegateForColumn(3, NormColumnDelegate(self.table))
        t_lay.addWidget(self.table)
        tabs.addTab(tab, "Уровень развития")
        lay.addWidget(tabs, stretch=1)

        reports_btn = GoldenActionButton("Ведомости", QIcon(document_icon(32)))
        reports_btn.clicked.connect(self.reports_requested.emit)
        animal_btn = GoldenActionButton("Оценка животными")
        animal_btn.clicked.connect(self._show_animal_grade)
        save_btn = GoldenActionButton("", QIcon(save_disk_icon(32)))
        save_btn.setToolTip("Сохранить ведомость в Word")
        save_btn.clicked.connect(self._save_to_word)
        back = GoldenActionButton("Назад", QIcon(door_icon(32)))
        back.clicked.connect(self.back_requested.emit)
        lay.addWidget(
            action_group_box(
                "Управление результатами",
                [reports_btn, animal_btn, save_btn, back],
            )
        )
        self.footer = StatusFooter()
        lay.addWidget(self.footer)
        set_expanding(tabs)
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
        status = "Дошкольник"
        self.info.setText(
            f"{APP_STATE.user_name}, {status} ({APP_STATE.user_age})\n"
            "Новосибирская область, г. Новосибирск, р. Центральный\n"
            "ВКИ, 3"
        )
        self.footer.refresh()
        self.table.setRowCount(0)
        session = get_session()
        if not session:
            return
        for ans in session.answers:
            row = self.table.rowCount()
            self.table.insertRow(row)
            result = "Верно" if ans.is_correct else "Неверно"
            score = "1" if ans.is_correct else "0"
            self.table.setItem(row, 0, QTableWidgetItem(""))
            self.table.setItem(row, 1, QTableWidgetItem(ans.task_type))
            self.table.setItem(row, 2, QTableWidgetItem(result))
            norm_grade = get_type_grade(APP_STATE.user_name, ans.task_type)
            if norm_grade is None:
                norm_grade = grade_from_percent(1 if ans.is_correct else 0, 1)
            norm_item = QTableWidgetItem("")
            style_norm_item(norm_item, norm_grade)
            self.table.setItem(row, 3, norm_item)
            self.table.setItem(row, 4, QTableWidgetItem(""))
            self.table.setItem(row, 5, QTableWidgetItem(""))
            self.table.setItem(row, 6, QTableWidgetItem(score))

    def _save_to_word(self) -> None:
        """Обработчик нажатия на кнопку с дискетой — экспорт ведомости в Word."""
        export_diag_results_to_docx(self, self.table, self.info.text())
