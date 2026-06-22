from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QTime, QUrl
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
)

from ui.adaptive import apply_adaptive_window, scaled_dimension, scaled_size, set_expanding
from ui.constants import SANS
from ui.icons import (
    VIDEO_CTRL_ICON,
    check_icon,
    forbid_icon,
    forward_10_icon,
    pause_icon,
    play_icon,
    rewind_10_icon,
    speaker_icon,
)
from ui.styles import window_title
from ui.widgets.common import GoldenActionButton, VideoControlButton


def _ms_to_text(ms: int) -> str:
    if ms < 0:
        ms = 0
    return QTime(0, 0).addMSecs(ms).toString("mm:ss")


class SirsVideoDialog(QDialog):
    """Воспроизведение видео — условие, решение, оценка животными."""

    def __init__(
        self,
        video_path: Path,
        *,
        title_suffix: str = "Видео",
        parent=None,
    ):
        super().__init__(parent)
        self._path = video_path
        self._duration_ms = 0
        self._seeking = False

        self.setWindowTitle(window_title(title_suffix))
        apply_adaptive_window(
            self,
            width_ratio=0.72,
            height_ratio=0.82,
            min_size=scaled_size(520, 420),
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
        controls.setObjectName("videoControlsPanel")
        controls_lay = QVBoxLayout(controls)
        controls_lay.setContentsMargins(10, 8, 10, 8)
        controls_lay.setSpacing(8)

        self._progress = QSlider(Qt.Orientation.Horizontal)
        self._progress.setRange(0, 0)
        self._progress.sliderPressed.connect(self._on_seek_start)
        self._progress.sliderReleased.connect(self._on_seek_end)
        controls_lay.addWidget(self._progress)

        row = QHBoxLayout()
        row.setSpacing(10)

        self._play_btn = VideoControlButton(
            play_icon(VIDEO_CTRL_ICON),
            tooltip="Воспроизведение / пауза",
        )
        self._play_btn.clicked.connect(self._toggle_play)
        row.addWidget(self._play_btn)

        back10 = VideoControlButton(
            rewind_10_icon(VIDEO_CTRL_ICON),
            tooltip="Назад на 10 секунд",
        )
        back10.clicked.connect(lambda: self._skip(-10_000))
        row.addWidget(back10)

        fwd10 = VideoControlButton(
            forward_10_icon(VIDEO_CTRL_ICON),
            tooltip="Вперёд на 10 секунд",
        )
        fwd10.clicked.connect(lambda: self._skip(10_000))
        row.addWidget(fwd10)

        row.addStretch()

        vol_icon = QLabel()
        vol_pm = speaker_icon(scaled_dimension(28, ref=600))
        vol_icon.setPixmap(vol_pm)
        vol_icon.setFixedSize(vol_pm.size())
        vol_icon.setStyleSheet("background: transparent; border: none;")
        row.addWidget(vol_icon)

        vol = QSlider(Qt.Orientation.Horizontal)
        vol.setObjectName("volumeSlider")
        vol.setRange(0, 100)
        vol.setValue(80)
        vol.setFixedWidth(scaled_dimension(140, ref=600))
        vol.valueChanged.connect(self._on_volume)
        row.addWidget(vol)
        controls_lay.addLayout(row)

        footer = QFrame()
        footer.setObjectName("videoDialogFooter")
        footer_lay = QHBoxLayout(footer)
        footer_lay.setContentsMargins(12, 10, 12, 10)
        footer_lay.setSpacing(16)
        ok = GoldenActionButton("OK", check_icon(32))
        ok.clicked.connect(self.accept)
        close = GoldenActionButton("Закрыть", forbid_icon(32))
        close.clicked.connect(self.reject)
        footer_lay.addStretch()
        footer_lay.addWidget(ok)
        footer_lay.addWidget(close)
        root.addWidget(controls)
        root.addWidget(footer)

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

    def _set_play_icon(self, playing: bool) -> None:
        pm = pause_icon(VIDEO_CTRL_ICON) if playing else play_icon(VIDEO_CTRL_ICON)
        self._play_btn.setIcon(QIcon(pm))
        self._play_btn.setIconSize(pm.size())

    def _load_video(self) -> None:
        if not self._path.is_file():
            self._status_label.setText("видео-решением не найден!")
            return
        self._player.setSource(QUrl.fromLocalFile(str(self._path.resolve())))
        self._player.play()

    def _on_duration(self, duration: int) -> None:
        self._duration_ms = max(0, int(duration))
        self._progress.setRange(0, self._duration_ms)

    def _on_position(self, position: int) -> None:
        if not self._seeking:
            self._progress.setValue(int(position))
        self._time_label.setText(_ms_to_text(int(position)))

    def _on_state(self, state: QMediaPlayer.PlaybackState) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self._set_play_icon(playing)

    def _on_error(self, _error, error_string: str = "") -> None:
        self._status_label.setText(error_string.strip() or "Ошибка воспроизведения")

    def _toggle_play(self) -> None:
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
        else:
            self._player.play()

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

    def _stop_playback(self) -> None:
        self._player.stop()
        self._player.setSource(QUrl())
        self._audio.setVolume(0.0)

    def closeEvent(self, event) -> None:
        self._stop_playback()
        super().closeEvent(event)

    def reject(self) -> None:
        self._stop_playback()
        super().reject()

    def accept(self) -> None:
        self._stop_playback()
        super().accept()
