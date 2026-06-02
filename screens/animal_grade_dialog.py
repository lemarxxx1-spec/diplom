from __future__ import annotations

from PyQt6.QtCore import Qt, QTime, QUrl
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ui.adaptive import (
    apply_adaptive_window,
    configure_vertical_weights,
    scaled_dimension,
    scaled_size,
    set_expanding,
)
from ui.animal_grades import animal_video_path, normalize_grade
from ui.constants import SANS
from ui.icons import check_icon, forbid_icon
from ui.styles import window_title
from ui.widgets.common import GoldenActionButton


def _ms_to_text(ms: int) -> str:
    if ms < 0:
        ms = 0
    return QTime(0, 0).addMSecs(ms).toString("mm:ss")


class AnimalGradeDialog(QDialog):
    """Окно воспроизведения видео «оценки животными» — как в оригинальном SIRS ((Видео))."""

    def __init__(self, grade: int | None = None, parent=None):
        super().__init__(parent)
        self._grade = normalize_grade(grade)
        self._duration_ms = 0
        self._seeking = False

        self.setWindowTitle(window_title("Видео"))
        dlg_min = scaled_size(520, 420)
        apply_adaptive_window(
            self,
            width_ratio=0.72,
            height_ratio=0.82,
            min_size=dlg_min,
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._video = QVideoWidget()
        self._video.setMinimumHeight(scaled_dimension(280, ref=600))
        self._video.setStyleSheet("background-color: #000000;")
        set_expanding(self._video)
        root.addWidget(self._video, stretch=1)

        status = QFrame()
        status.setStyleSheet("background-color: #000000; color: #FFFFFF;")
        status_lay = QHBoxLayout(status)
        status_lay.setContentsMargins(8, 2, 8, 2)
        self._status_label = QLabel("Воспроизведение")
        self._status_label.setFont(QFont(SANS, 9))
        self._status_label.setStyleSheet("color: #FFFFFF; background: transparent;")
        self._time_label = QLabel("00:00")
        self._time_label.setFont(QFont(SANS, 9))
        self._time_label.setStyleSheet("color: #FFFFFF; background: transparent;")
        self._time_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        status_lay.addWidget(self._status_label)
        status_lay.addStretch()
        status_lay.addWidget(self._time_label)
        root.addWidget(status)

        controls = QFrame()
        controls.setStyleSheet("background-color: #F0F0F0; border-top: 1px solid #999999;")
        controls_lay = QVBoxLayout(controls)
        controls_lay.setContentsMargins(8, 6, 8, 6)
        controls_lay.setSpacing(6)

        self._progress = QSlider(Qt.Orientation.Horizontal)
        self._progress.setRange(0, 0)
        self._progress.setStyleSheet(
            "QSlider::groove:horizontal { height: 6px; background: #D0D0D0; }"
            "QSlider::handle:horizontal { width: 12px; margin: -4px 0; background: #0066CC; }"
        )
        self._progress.sliderPressed.connect(self._on_seek_start)
        self._progress.sliderReleased.connect(self._on_seek_end)
        controls_lay.addWidget(self._progress)

        row = QHBoxLayout()
        row.setSpacing(8)

        btn_style = (
            "QPushButton { background: #0066CC; color: white; border: 1px solid #004499; "
            "border-radius: 12px; min-width: 24px; min-height: 24px; font-size: 10pt; }"
            "QPushButton:pressed { background: #004499; }"
        )
        small_style = (
            "QPushButton { background: #E8E8E8; color: #333; border: 1px solid #999; "
            "min-width: 22px; min-height: 22px; font-size: 9pt; }"
        )

        self._play_btn = QPushButton("❚❚")
        self._play_btn.setToolTip("Пауза / воспроизведение")
        self._play_btn.setStyleSheet(btn_style)
        self._play_btn.clicked.connect(self._toggle_play)
        row.addWidget(self._play_btn)

        stop_btn = QPushButton("■")
        stop_btn.setToolTip("Стоп")
        stop_btn.setStyleSheet(small_style)
        stop_btn.clicked.connect(self._stop)
        row.addWidget(stop_btn)

        back_btn = QPushButton("◀◀")
        back_btn.setToolTip("Назад")
        back_btn.setStyleSheet(small_style)
        back_btn.clicked.connect(lambda: self._skip(-5000))
        row.addWidget(back_btn)

        fwd_btn = QPushButton("▶▶")
        fwd_btn.setToolTip("Вперёд")
        fwd_btn.setStyleSheet(small_style)
        fwd_btn.clicked.connect(lambda: self._skip(5000))
        row.addWidget(fwd_btn)

        row.addStretch()

        vol_lbl = QLabel("🔊")
        vol_lbl.setStyleSheet("background: transparent;")
        row.addWidget(vol_lbl)

        self._volume = QSlider(Qt.Orientation.Horizontal)
        self._volume.setRange(0, 100)
        self._volume.setValue(80)
        self._volume.setFixedWidth(90)
        self._volume.setStyleSheet(
            "QSlider::groove:horizontal { height: 4px; background: #D0D0D0; }"
            "QSlider::handle:horizontal { width: 10px; margin: -3px 0; background: #0066CC; }"
        )
        self._volume.valueChanged.connect(self._on_volume)
        row.addWidget(self._volume)

        controls_lay.addLayout(row)
        root.addWidget(controls)

        footer = QWidget()
        footer.setObjectName("videoDialogFooter")
        footer.setStyleSheet(
            "#videoDialogFooter {"
            "  background: qlineargradient(x1:0, y1:0, x2:0, y2:1,"
            "    stop:0 #F5EDD8, stop:1 #D4C48E);"
            "  border-top: 1px solid #8B7A3A;"
            "}"
        )
        footer_lay = QHBoxLayout(footer)
        footer_lay.setContentsMargins(12, 10, 12, 10)
        footer_lay.setSpacing(16)

        ok_btn = GoldenActionButton("OK", QIcon(check_icon(32)))
        ok_btn.clicked.connect(self.accept)
        cancel_btn = GoldenActionButton("Отмена", QIcon(forbid_icon(32)))
        cancel_btn.clicked.connect(self.reject)
        footer_lay.addWidget(ok_btn, stretch=1)
        footer_lay.addWidget(cancel_btn, stretch=1)
        root.addWidget(footer)

        configure_vertical_weights(root, [1, 0, 0, 0])

        self._player = QMediaPlayer(self)
        self._audio = QAudioOutput(self)
        self._player.setAudioOutput(self._audio)
        self._player.setVideoOutput(self._video)
        self._audio.setVolume(0.8)

        self._player.durationChanged.connect(self._on_duration)
        self._player.positionChanged.connect(self._on_position)
        self._player.playbackStateChanged.connect(self._on_state)
        self._player.errorOccurred.connect(self._on_error)

        self._load_video()

    def _load_video(self) -> None:
        path = animal_video_path(self._grade)
        if not path:
            self._status_label.setText("Видеофайл не найден")
            return
        self._player.setSource(QUrl.fromLocalFile(str(path.resolve())))
        self._player.play()
        self._update_play_button(paused=False)

    def _on_duration(self, duration: int) -> None:
        self._duration_ms = max(0, int(duration))
        self._progress.setRange(0, self._duration_ms)

    def _on_position(self, position: int) -> None:
        if not self._seeking:
            self._progress.setValue(int(position))
        self._time_label.setText(_ms_to_text(int(position)))

    def _on_state(self, state: QMediaPlayer.PlaybackState) -> None:
        paused = state != QMediaPlayer.PlaybackState.PlayingState
        self._update_play_button(paused)

    def _on_error(self, _error, error_string: str = "") -> None:
        text = error_string.strip() or "Ошибка воспроизведения"
        self._status_label.setText(text)

    def _update_play_button(self, paused: bool) -> None:
        self._play_btn.setText("▶" if paused else "❚❚")

    def _toggle_play(self) -> None:
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
        else:
            self._player.play()

    def _stop(self) -> None:
        self._player.stop()
        self._progress.setValue(0)
        self._time_label.setText("00:00")

    def _skip(self, delta_ms: int) -> None:
        pos = max(0, min(self._duration_ms, self._player.position() + delta_ms))
        self._player.setPosition(pos)

    def _on_volume(self, value: int) -> None:
        self._audio.setVolume(value / 100.0)

    def _on_seek_start(self) -> None:
        self._seeking = True

    def _on_seek_end(self) -> None:
        self._seeking = False
        self._player.setPosition(self._progress.value())

    def closeEvent(self, event) -> None:
        self._player.stop()
        self._player.setSource(QUrl())
        super().closeEvent(event)

    def reject(self) -> None:
        self._player.stop()
        self._player.setSource(QUrl())
        super().reject()

    def accept(self) -> None:
        self._player.stop()
        self._player.setSource(QUrl())
        super().accept()
