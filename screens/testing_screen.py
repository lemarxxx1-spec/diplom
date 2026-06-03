from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QButtonGroup,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from services.audio import AudioPlayer, ensure_instruction_audio
from services.session import TaskAnswer, get_session, record_answer, start_session
from services.settings import load_settings
from tasks.loader import AnalogyTask, tasks_for_session
from ui.constants import SANS
from ui.icons import ACTION_BTN_ICON, back_icon, exit_icon, next_icon
from ui.state import APP_STATE
from ui.widgets.common import GoldenActionButton, SpeakerButton, StatusFooter


class TestingScreen(QWidget):
    back_requested = pyqtSignal()
    session_finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tasks: list[AnalogyTask] = []
        self._index = 0
        self._elapsed = 0
        self._grid_labels: list[list[QLabel]] = []
        self._option_buttons: list[QPushButton] = []
        self._option_labels: dict[str, str] = {}
        self._audio = AudioPlayer()

        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.subtitle = QLabel()
        self.subtitle.setFont(QFont(SANS, 10, QFont.Weight.Bold))
        top.addWidget(self.subtitle)
        top.addStretch()
        self.timer_label = QLabel("⏳ 0:00:00 / 0:01:00")
        top.addWidget(self.timer_label)
        lay.addLayout(top)

        body = QHBoxLayout()
        self.tasks_box = QGroupBox("Задачи (0)")
        t_lay = QVBoxLayout(self.tasks_box)
        self.task_list = QListWidget()
        self.task_list.currentRowChanged.connect(self._on_task_selected)
        t_lay.addWidget(self.task_list)
        body.addWidget(self.tasks_box)

        self.cond_box = QGroupBox("Условие задачи")
        self.cond_lay = QVBoxLayout(self.cond_box)
        self.instruction = QLabel()
        self.instruction.setWordWrap(True)
        self.cond_lay.addWidget(self.instruction)
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(4)
        self.cond_lay.addWidget(self.grid_widget)
        self.cond_lay.addStretch()
        body.addWidget(self.cond_box, stretch=2)

        self.answers_box = QGroupBox("Варианты ответа")
        self.answers_lay = QVBoxLayout(self.answers_box)
        self.answer_group = QButtonGroup(self)
        self.answer_group.buttonClicked.connect(self._on_answer_selected)
        body.addWidget(self.answers_box)
        lay.addLayout(body, stretch=1)

        bottom = QHBoxLayout()
        info = QVBoxLayout()
        self.user_name = QLabel()
        self.user_age = QLabel()
        info.addWidget(self.user_name)
        info.addWidget(self.user_age)
        bottom.addLayout(info)

        extra = QGroupBox("Дополнительно к условию")
        e_lay = QHBoxLayout(extra)
        self.audio_btn = SpeakerButton()
        self.audio_btn.clicked.connect(self._play_instruction)
        e_lay.addWidget(self.audio_btn)
        bottom.addWidget(extra)

        ctrl = QGroupBox("Управление")
        c_lay = QHBoxLayout(ctrl)
        self.back_btn = GoldenActionButton("Назад", back_icon(ACTION_BTN_ICON))
        self.back_btn.clicked.connect(self._go_back)
        self.next_btn = GoldenActionButton("Далее", next_icon(ACTION_BTN_ICON))
        self.next_btn.setEnabled(False)
        self.next_btn.clicked.connect(self._go_next)
        exit_btn = GoldenActionButton("", exit_icon(ACTION_BTN_ICON))
        exit_btn.clicked.connect(self._exit)
        c_lay.addWidget(self.back_btn)
        c_lay.addWidget(self.next_btn)
        c_lay.addWidget(exit_btn)
        bottom.addWidget(ctrl)
        lay.addLayout(bottom)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start_session(self) -> None:
        settings = load_settings()
        count = settings.get("tasks_in_self_work", 3)
        task_types = APP_STATE.task_types or ["Аналогия"]
        self._tasks = tasks_for_session(task_types, count)
        if not self._tasks:
            self._tasks = tasks_for_session(["Аналогия"], count)

        start_session(APP_STATE.mode or "diag", APP_STATE.level_id or 0, task_types)
        self._index = 0
        self._elapsed = 0
        self._populate_task_list()
        self._show_task(0)
        self._refresh_student_info()
        self.footer.refresh()

    def _refresh_student_info(self) -> None:
        self.user_name.setText(APP_STATE.student_full_name)
        group = APP_STATE.user_group.strip()
        self.user_age.setText(f"Группа {group}" if group else "")

    def _populate_task_list(self) -> None:
        self.task_list.blockSignals(True)
        self.task_list.clear()
        for i in range(len(self._tasks)):
            self.task_list.addItem(f"{i + 1}.")
        self.tasks_box.setTitle(f"Задачи ({len(self._tasks)})")
        self.task_list.blockSignals(False)

    def _show_task(self, index: int) -> None:
        if not self._tasks or index < 0 or index >= len(self._tasks):
            return
        self._index = index
        task = self._tasks[index]
        self.task_list.setCurrentRow(index)

        task_type = task.type
        self.subtitle.setText(
            f"1. 0 уровень (Дошкольники) -> {index + 1}. {task_type}"
        )
        self.instruction.setText(task.instruction)
        self._build_grid(task.grid)
        self._build_options(task.options)
        self._elapsed = 0
        self._update_timer(task.time_limit_sec)
        self._timer.start(1000)
        self.next_btn.setEnabled(False)
        self.back_btn.setEnabled(index > 0)

    def _build_grid(self, grid: list[list[str]]) -> None:
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._grid_labels.clear()
        for r, row in enumerate(grid):
            row_labels = []
            for c, sym in enumerate(row):
                cell = QLabel(sym if sym else " ")
                cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
                cell.setMinimumSize(52, 52)
                cell.setStyleSheet(
                    "border:2px solid #228B22; background:white; font-size:20pt;"
                )
                self.grid_layout.addWidget(cell, r, c)
                row_labels.append(cell)
            self._grid_labels.append(row_labels)

    def _build_options(self, options) -> None:
        while self.answers_lay.count():
            item = self.answers_lay.takeAt(0)
            if item.layout():
                while item.layout().count():
                    sub = item.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()
            elif item.widget():
                item.widget().deleteLater()
        self.answer_group = QButtonGroup(self)
        self.answer_group.buttonClicked.connect(self._on_answer_selected)
        self._option_buttons.clear()
        self._option_labels.clear()

        for i, opt in enumerate(options):
            row = QHBoxLayout()
            sym_l = QLabel(opt.symbol)
            sym_l.setFixedSize(40, 40)
            sym_l.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sym_l.setStyleSheet("border:1px solid #6B5A2E; background:white; font-size:16pt;")
            row.addWidget(sym_l)
            btn = QPushButton(opt.label)
            btn.setObjectName("optionAnswerBtn")
            btn.setCheckable(True)
            btn.setFont(QFont(SANS, 11, QFont.Weight.Bold))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.answer_group.addButton(btn, i)
            self._option_buttons.append(btn)
            self._option_labels[opt.label] = opt.symbol
            row.addWidget(btn)
            row.addStretch()
            self.answers_lay.addLayout(row)

    def _on_answer_selected(self) -> None:
        self.next_btn.setEnabled(True)

    def _play_instruction(self) -> None:
        if not self._tasks or self._index >= len(self._tasks):
            return
        task = self._tasks[self._index]
        mode = APP_STATE.mode or "diag"
        rel = f"audio/{mode}/task_{task.id}_instruction.wav"
        path = ensure_instruction_audio(task.instruction, rel)
        self._audio.play_file(path)

    def _on_task_selected(self, row: int) -> None:
        if row >= 0 and row < len(self._tasks):
            self._timer.stop()
            self._show_task(row)

    def _selected_label(self) -> str | None:
        checked = self.answer_group.checkedButton()
        return checked.text() if checked else None

    def _tick(self) -> None:
        self._elapsed += 1
        if self._tasks:
            self._update_timer(self._tasks[self._index].time_limit_sec)

    def _update_timer(self, limit: int) -> None:
        def fmt(sec: int) -> str:
            m, s = divmod(max(0, sec), 60)
            return f"{m}:{s:02d}"

        self.timer_label.setText(f"⏳ {fmt(self._elapsed)} / {fmt(limit)}")

    def _go_back(self) -> None:
        if self._index > 0:
            self._timer.stop()
            self._show_task(self._index - 1)

    def _go_next(self) -> None:
        selected = self._selected_label()
        if not selected or not self._tasks:
            return
        task = self._tasks[self._index]
        is_correct = selected == task.correct
        record_answer(
            TaskAnswer(
                task_id=task.id,
                task_type=task.type,
                selected=selected,
                correct=task.correct,
                is_correct=is_correct,
                time_sec=self._elapsed,
            )
        )
        settings = load_settings()
        if not is_correct and settings.get("smileys_on_error"):
            QMessageBox.information(self, "СИРС", "😊 Попробуй ещё раз в следующий раз!")

        self._timer.stop()
        if self._index + 1 < len(self._tasks):
            self._show_task(self._index + 1)
        else:
            session = get_session()
            if session and settings.get("applause"):
                QMessageBox.information(
                    self,
                    "СИРС",
                    f"Готово! Баллов: {session.score} из {session.total}",
                )
            self.session_finished.emit()

    def _exit(self) -> None:
        self._timer.stop()
        self._audio.stop()
        self.back_requested.emit()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._refresh_student_info()
        self.footer.refresh()
