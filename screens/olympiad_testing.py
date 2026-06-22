from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from services.audio import AudioPlayer, speak_lesson_instruction
from services.settings import load_settings
from services.session import TaskAnswer, finish_session, record_answer, start_session
from tasks.olympiad_loader import ImageMatrixTask, OlympiadLesson, load_lesson
from ui.adaptive import scaled_dimension
from ui.assets import asset_path
from ui.constants import SANS
from ui.video_dialog import SirsVideoDialog
from ui.icons import (
    ACTION_BTN_ICON,
    back_icon,
    exit_icon,
    next_icon,
    task_arrow_icon,
    task_check_icon,
    task_wrong_icon,
)
from ui.state import APP_STATE
from ui.widgets.common import GoldenActionButton, SpeakerButton, StatusFooter

SESSION_LIMIT_SEC = 40 * 60
_OPTION_STYLE_NORMAL = "border:1px solid #333; background:white;"
_OPTION_STYLE_BLINK_ON = "border:3px solid #228B22; background:#EEFFEE;"
_OPTION_STYLE_BLINK_OFF = "border:3px solid #FFD700; background:#FFFDE0;"


def _fmt_time(sec: int) -> str:
    h, rem = divmod(max(0, sec), 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}"


class ScaledImageLabel(QLabel):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._source = QPixmap()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        self.setMinimumSize(80, 80)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def set_source(self, pm: QPixmap) -> None:
        self._source = pm
        self._rescale()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rescale()

    def _rescale(self) -> None:
        if self._source.isNull():
            self.clear()
            return
        side = min(self.width(), self.height())
        if side < 8:
            return
        self.setPixmap(
            self._source.scaled(
                side,
                side,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )


class OlympiadTestingScreen(QWidget):
    back_requested = pyqtSignal()
    session_finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lesson: OlympiadLesson | None = None
        self._index = 0
        self._task_elapsed = 0
        self._session_elapsed = 0
        self._task_results: dict[int, bool] = {}
        self._answers: dict[int, str | list[str]] = {}
        self._option_toggle_buttons: list[QPushButton] = []
        self._option_images_by_id: dict[str, ScaledImageLabel] = {}
        self._blink_widgets: list[ScaledImageLabel] = []
        self._blink_on = False
        self._locked_task_indices: set[int] = set()
        self._audio = AudioPlayer()
        self._option_images: list[ScaledImageLabel] = []
        self._task_pixmap = QPixmap()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(4)

        top = QHBoxLayout()
        self.subtitle = QLabel()
        self.subtitle.setFont(QFont(SANS, 10, QFont.Weight.Bold))
        self.subtitle.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        top.addWidget(self.subtitle, stretch=1)
        self.timer_label = QLabel("⏳ 0:00:00 / 0:00:00 / 0:40:00")
        self.timer_label.setFont(QFont(SANS, 10, QFont.Weight.Bold))
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.timer_label)
        lay.addLayout(top)

        body = QHBoxLayout()
        body.setSpacing(6)

        self.tasks_box = QGroupBox("Задачи (0)")
        self.tasks_box.setMinimumWidth(scaled_dimension(110, ref=800))
        self.tasks_box.setMaximumWidth(scaled_dimension(160, ref=800))
        t_lay = QVBoxLayout(self.tasks_box)
        t_lay.setSpacing(4)
        self.task_nav_btn = QPushButton(">")
        self.task_nav_btn.setFont(QFont(SANS, 14, QFont.Weight.Bold))
        self.task_nav_btn.setMinimumHeight(36)
        self.task_nav_btn.setStyleSheet(
            "QPushButton {"
            "background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            "stop:0 #FFFEF5, stop:1 #E6D5A7);"
            "border: 1px solid #6B5A2E; border-radius: 3px; }"
            "QPushButton:hover { background: #F0E6B8; }"
        )
        t_lay.addWidget(self.task_nav_btn)
        self.task_list = QListWidget()
        self.task_list.setObjectName("taskList")
        self.task_list.currentRowChanged.connect(self._on_task_selected)
        t_lay.addWidget(self.task_list, stretch=1)
        body.addWidget(self.tasks_box)

        self.cond_box = QGroupBox("Условие задачи")
        c_lay = QVBoxLayout(self.cond_box)
        self.instruction = QLabel()
        self.instruction.setWordWrap(True)
        self.instruction.setFont(QFont(SANS, 10))
        c_lay.addWidget(self.instruction)
        self.task_image = ScaledImageLabel()
        self.task_image.setStyleSheet("background:white; border:2px solid #228B22;")
        c_lay.addWidget(self.task_image, stretch=1)
        body.addWidget(self.cond_box, stretch=3)

        self.answers_box = QGroupBox("Варианты ответа")
        self.answers_box.setObjectName("answersPanel")
        self.answers_box.setMinimumWidth(scaled_dimension(220, ref=800))
        ans_outer = QVBoxLayout(self.answers_box)
        ans_outer.setContentsMargins(4, 12, 4, 4)
        self.options_scroll = QScrollArea()
        self.options_scroll.setWidgetResizable(True)
        self.options_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.options_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.options_widget = QWidget()
        self.options_lay = QVBoxLayout(self.options_widget)
        self.options_lay.setSpacing(2)
        self.options_scroll.setWidget(self.options_widget)
        ans_outer.addWidget(self.options_scroll)
        self.answer_group = QButtonGroup(self)
        self.answer_group.buttonClicked.connect(self._on_answer)
        body.addWidget(self.answers_box, stretch=2)
        lay.addLayout(body, stretch=1)

        bottom = QHBoxLayout()
        bottom.setSpacing(6)
        info = QVBoxLayout()
        self.user_name = QLabel()
        self.user_age = QLabel()
        self.user_name.setFont(QFont(SANS, 10, QFont.Weight.Bold))
        self.user_age.setFont(QFont(SANS, 10))
        info.addWidget(self.user_name)
        info.addWidget(self.user_age)
        info.addStretch()
        bottom.addLayout(info)

        extra = QGroupBox("Дополнительно к условию")
        extra.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        e_lay = QHBoxLayout(extra)
        self.audio_btn = SpeakerButton()
        self.audio_btn.clicked.connect(self._play_instruction)
        e_lay.addWidget(self.audio_btn)
        bottom.addWidget(extra, stretch=2)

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
        bottom.addWidget(ctrl, stretch=2)
        lay.addLayout(bottom)

        self.progress = QProgressBar()
        self.progress.setObjectName("testProgress")
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFormat("%p%")
        self.progress.setTextVisible(True)
        lay.addWidget(self.progress)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._blink_timer = QTimer(self)
        self._blink_timer.setInterval(450)
        self._blink_timer.timeout.connect(self._blink_correct_tick)

    def start_lesson(self, lesson_id: str, mode: str = "olympiad") -> None:
        self._begin_lesson(load_lesson(lesson_id), mode, lesson_id=lesson_id)

    def start_lesson_object(
        self, lesson: OlympiadLesson, mode: str = "self", lesson_id: str = "self_work"
    ) -> None:
        self._begin_lesson(lesson, mode, lesson_id=lesson_id)

    def _refresh_student_info(self) -> None:
        self.user_name.setText(APP_STATE.student_full_name)
        group = APP_STATE.user_group.strip()
        self.user_age.setText(f"Группа {group}" if group else "")

    def _begin_lesson(
        self, lesson: OlympiadLesson, mode: str, lesson_id: str = ""
    ) -> None:
        self._lesson = lesson
        APP_STATE.mode = mode
        APP_STATE.level_id = 0
        if mode == "self":
            APP_STATE.task_types = [lesson.category] if lesson.category else []
        else:
            APP_STATE.task_types = [lesson.category]
        start_session(mode, 0, APP_STATE.task_types, lesson_id=lesson_id or lesson.id)

        self._index = 0
        self._task_elapsed = 0
        self._session_elapsed = 0
        self._task_results = {}
        self._answers = {}
        self._locked_task_indices = set()
        self._stop_correct_blink()
        self.instruction.setText(self._lesson.instruction)
        self.tasks_box.setTitle(f"Задачи ({len(self._lesson.tasks)})")
        self._refresh_student_info()
        self.footer.refresh()
        self._refresh_task_list()
        self._update_progress()
        self._show_task(0)

    def _play_instruction(self) -> None:
        if not self._lesson:
            return
        task = self._lesson.tasks[self._index]
        instruction = task.instruction or self._lesson.instruction
        instruction_audio = task.instruction_audio or self._lesson.instruction_audio
        speak_lesson_instruction(
            {
                "instruction": instruction,
                "instruction_audio": instruction_audio,
            },
            self._audio,
        )

    def _show_task(self, index: int) -> None:
        if not self._lesson or index < 0 or index >= len(self._lesson.tasks):
            return
        if APP_STATE.mode == "self" and index in self._locked_task_indices:
            self.task_list.blockSignals(True)
            self.task_list.setCurrentRow(self._index)
            self.task_list.blockSignals(False)
            return
        self._index = index
        self._stop_correct_blink()
        task = self._lesson.tasks[index]
        self.task_list.blockSignals(True)
        self.task_list.setCurrentRow(index)
        self.task_list.blockSignals(False)
        self._refresh_task_list()
        if APP_STATE.mode == "diag":
            self.subtitle.setText(
                f"1. 0 уровень (Дошкольники) -> {self._lesson.title}"
            )
        elif APP_STATE.mode == "self":
            self.subtitle.setText(
                f"1. 0 уровень (Дошкольники) -> {self._lesson.category}"
            )
        else:
            self.subtitle.setText(
                f"1. 0 уровень (Дошкольники) -> {self._lesson.category} -> {task.id}."
            )
        self.instruction.setText(task.instruction or self._lesson.instruction)
        image_rel = (task.image or "").strip()
        if image_rel:
            self._task_pixmap = QPixmap(str(asset_path(image_rel)))
            self.task_image.setVisible(True)
            self.task_image.set_source(self._task_pixmap)
        else:
            self._task_pixmap = QPixmap()
            self.task_image.clear()
            self.task_image.setVisible(False)
        self._build_options(task)
        self._task_elapsed = 0
        self._update_timer()
        if not self._timer.isActive():
            self._timer.start(1000)
        locked = APP_STATE.mode == "self" and index in self._locked_task_indices
        self.next_btn.setEnabled(locked or self._index in self._answers)
        if APP_STATE.mode == "self":
            self.back_btn.setEnabled(False)
            self.task_list.setEnabled(True)
        else:
            self.back_btn.setEnabled(index > 0)

    def _refresh_task_list(self) -> None:
        if not self._lesson:
            return
        current = self._index
        self.task_list.clear()
        for i, task in enumerate(self._lesson.tasks):
            item = QListWidgetItem(f"{task.id}.")
            if i in self._task_results:
                if self._task_results[i]:
                    item.setIcon(QIcon(task_check_icon()))
                elif APP_STATE.mode == "self":
                    item.setIcon(QIcon(task_wrong_icon()))
                    item.setForeground(QBrush(QColor("#CC0000")))
                else:
                    item.setIcon(QIcon(task_check_icon()))
            elif i == current:
                item.setIcon(QIcon(task_arrow_icon()))
            if APP_STATE.mode == "self" and i in self._locked_task_indices:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
            self.task_list.addItem(item)
        self.task_list.setCurrentRow(current)

    def _build_options(self, task: ImageMatrixTask) -> None:
        while self.options_lay.count():
            item = self.options_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())
        self._option_images.clear()
        self._option_images_by_id.clear()
        self._option_toggle_buttons.clear()
        self.answer_group = QButtonGroup(self)
        self.answer_group.setExclusive(not task.multiple)
        if not task.multiple:
            self.answer_group.buttonClicked.connect(self._on_answer)

        for i, opt in enumerate(task.options):
            row = QHBoxLayout()
            row.setSpacing(8)
            n_opts = len(task.options)
            img_min = 88 if n_opts >= 6 else 72
            img_max = 140 if n_opts >= 6 else 110
            img = ScaledImageLabel()
            img.setMinimumSize(img_min, img_min)
            img.setMaximumHeight(img_max)
            img.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Expanding,
            )
            img.setStyleSheet(_OPTION_STYLE_NORMAL)
            pm = QPixmap(str(asset_path(opt.image)))
            if not pm.isNull():
                img.set_source(pm)
            self._option_images.append(img)
            self._option_images_by_id[opt.id] = img
            row.addWidget(img, stretch=1)

            btn = QPushButton(opt.label)
            btn.setObjectName("optionAnswerBtn")
            btn.setCheckable(True)
            btn.setFont(QFont(SANS, 11, QFont.Weight.Bold))
            btn.setProperty("option_id", opt.id)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if task.multiple:
                btn.clicked.connect(self._on_answer)
                self._option_toggle_buttons.append(btn)
            else:
                self.answer_group.addButton(btn, i)
            img.clicked.connect(lambda _=False, b=btn: self._click_option(b, task.multiple))
            row.addWidget(btn)
            row.addStretch(1)
            wrap = QWidget()
            wrap.setLayout(row)
            wrap.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Expanding,
            )
            self.options_lay.addWidget(wrap, stretch=1)

        saved = self._answers.get(task.id)
        if saved:
            if task.multiple and isinstance(saved, list):
                for btn in self._option_toggle_buttons:
                    if btn.property("option_id") in saved:
                        btn.setChecked(True)
            elif not task.multiple and isinstance(saved, str):
                for btn in self.answer_group.buttons():
                    if btn.property("option_id") == saved:
                        btn.setChecked(True)
                        break
        if saved and APP_STATE.mode == "self":
            self._lock_options()
            if not task.multiple:
                QTimer.singleShot(0, lambda: self._handle_self_answer(task))

    def _click_option(self, btn: QPushButton, multiple: bool) -> None:
        if not btn.isEnabled():
            return
        if multiple:
            btn.setChecked(not btn.isChecked())
            self._on_answer()
        else:
            btn.setChecked(True)

    def _lock_options(self) -> None:
        for btn in self.answer_group.buttons():
            btn.setEnabled(False)
            btn.setCursor(Qt.CursorShape.ArrowCursor)
        for btn in self._option_toggle_buttons:
            btn.setEnabled(False)
            btn.setCursor(Qt.CursorShape.ArrowCursor)
        for img in self._option_images:
            img.setCursor(Qt.CursorShape.ArrowCursor)

    def _is_task_correct(self, task: ImageMatrixTask) -> bool:
        if task.multiple:
            selected = self._selected_ids()
            return set(selected) == set(task.correct_ids or [])
        selected = self._selected_id()
        return bool(selected) and selected == task.correct

    def _clear_layout(self, layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _on_answer(self) -> None:
        if not self._lesson:
            return
        task = self._lesson.tasks[self._index]
        if APP_STATE.mode == "self" and self._index in self._locked_task_indices:
            return
        if task.multiple:
            selected = self._selected_ids()
            if not selected:
                return
            self._answers[task.id] = selected
        else:
            selected = self._selected_id()
            if selected is None:
                return
            self._answers[task.id] = selected
        if APP_STATE.mode == "self":
            if task.multiple:
                self.next_btn.setEnabled(bool(selected))
                return
            self._handle_self_answer(task)
            return
        self.next_btn.setEnabled(True)

    def _correct_option_ids(self, task: ImageMatrixTask) -> set[str]:
        if task.multiple and task.correct_ids:
            return set(task.correct_ids)
        return {task.correct} if task.correct else set()

    def _stop_correct_blink(self) -> None:
        self._blink_timer.stop()
        for img in self._blink_widgets:
            img.setStyleSheet(_OPTION_STYLE_NORMAL)
        self._blink_widgets.clear()
        self._blink_on = False

    def _blink_correct_tick(self) -> None:
        self._blink_on = not self._blink_on
        style = _OPTION_STYLE_BLINK_ON if self._blink_on else _OPTION_STYLE_BLINK_OFF
        for img in self._blink_widgets:
            img.setStyleSheet(style)

    def _start_correct_blink(self, task: ImageMatrixTask) -> None:
        correct_ids = self._correct_option_ids(task)
        widgets = [
            self._option_images_by_id[opt_id]
            for opt_id in correct_ids
            if opt_id in self._option_images_by_id
        ]
        if not widgets:
            return
        self._blink_widgets = widgets
        self._blink_on = False
        self._blink_timer.start()
        self._blink_correct_tick()

    def _handle_self_answer(self, task: ImageMatrixTask) -> None:
        is_correct = self._is_task_correct(task)
        if not is_correct:
            settings = load_settings()
            if settings.get("smileys_on_error"):
                QMessageBox.information(
                    self,
                    "СИРС",
                    "😊 Попробуй ещё раз в следующий раз!",
                )
            else:
                QMessageBox.information(self, "СИРС", "Выполнено неверно")
            self._start_correct_blink(task)
            self._offer_solution_video(task)
        else:
            self._stop_correct_blink()

        self._lock_options()
        self._locked_task_indices.add(self._index)
        self._task_results[self._index] = is_correct
        self._refresh_task_list()
        self.next_btn.setEnabled(True)

    def _offer_solution_video(self, task: ImageMatrixTask) -> None:
        rel = (task.solve_video or "").strip()
        if not rel or not asset_path(rel).is_file():
            return
        answer = QMessageBox.question(
            self,
            "СИРС",
            "Показать решение задачи?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        path = asset_path(rel)
        dlg = SirsVideoDialog(path, title_suffix="Видео-решение", parent=self)
        dlg.exec()

    def _selected_id(self) -> str | None:
        btn = self.answer_group.checkedButton()
        return btn.property("option_id") if btn else None

    def _selected_ids(self) -> list[str]:
        return [
            btn.property("option_id")
            for btn in self._option_toggle_buttons
            if btn.isChecked()
        ]

    def _on_task_selected(self, row: int) -> None:
        if row < 0 or not self._lesson or row >= len(self._lesson.tasks):
            return
        if APP_STATE.mode == "self":
            if row in self._locked_task_indices or row != self._index:
                self.task_list.blockSignals(True)
                self.task_list.setCurrentRow(self._index)
                self.task_list.blockSignals(False)
            return
        if row != self._index:
            self._show_task(row)

    def _tick(self) -> None:
        self._task_elapsed += 1
        self._session_elapsed += 1
        self._update_timer()

    def _update_timer(self) -> None:
        self.timer_label.setText(
            f"⏳ {_fmt_time(self._task_elapsed)} / "
            f"{_fmt_time(self._session_elapsed)} / "
            f"{_fmt_time(SESSION_LIMIT_SEC)}"
        )

    def _update_progress(self) -> None:
        if not self._lesson:
            self.progress.setValue(0)
            return
        total = len(self._lesson.tasks)
        done = len(self._task_results)
        self.progress.setValue(int(done / total * 100) if total else 0)

    def _go_back(self) -> None:
        if APP_STATE.mode == "self":
            return
        if self._index > 0:
            self._show_task(self._index - 1)

    def _go_next(self) -> None:
        if not self._lesson:
            return
        task = self._lesson.tasks[self._index]
        if APP_STATE.mode == "self":
            if task.multiple and self._index not in self._locked_task_indices:
                if task.multiple:
                    selected = self._selected_ids()
                    if not selected:
                        return
                self._handle_self_answer(task)
            elif self._index not in self._locked_task_indices:
                return
        if task.multiple:
            selected = self._selected_ids()
            if not selected:
                return
            correct_ids = set(task.correct_ids or [])
            is_correct = set(selected) == correct_ids
            selected_str = ",".join(sorted(selected))
            correct_str = ",".join(sorted(correct_ids))
        else:
            selected = self._selected_id()
            if not selected:
                return
            is_correct = selected == task.correct
            selected_str = selected
            correct_str = task.correct
        record_answer(
            TaskAnswer(
                task_id=task.id,
                task_type=task.task_type or (self._lesson.category if self._lesson else "Олимпиада"),
                selected=selected_str,
                correct=correct_str,
                is_correct=is_correct,
                time_sec=self._task_elapsed,
                complexity=getattr(task, "complexity", "") or "Самые простые",
            )
        )
        if APP_STATE.mode == "self" and task.sirs_id:
            from services.self_work_history import mark_seen

            mark_seen(APP_STATE.user_name, task.sirs_id)
        self._answers[task.id] = selected if task.multiple else selected_str
        self._task_results[self._index] = is_correct
        self._update_progress()
        self._refresh_task_list()
        if self._index + 1 < len(self._lesson.tasks):
            self._show_task(self._index + 1)
        else:
            self._timer.stop()
            finish_session(self._session_elapsed)
            self.session_finished.emit()

    def _exit(self) -> None:
        self._timer.stop()
        self._stop_correct_blink()
        self._audio.stop()
        self.back_requested.emit()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if not self._task_pixmap.isNull():
            self.task_image.set_source(self._task_pixmap)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._refresh_student_info()
        self.footer.refresh()
