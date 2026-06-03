from __future__ import annotations

from PyQt6.QtCore import Qt, QSize, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics, QIcon
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.adaptive import is_compact_screen, scaled_dimension
from ui.constants import SERIF, SANS
from ui.icons import (
    ACTION_BTN_ICON,
    VIDEO_CTRL_ICON,
    help_icon,
    menu_icon,
    sirs_logo,
    speaker_icon,
    SPEAKER_BTN_ICON,
)
from ui.state import APP_STATE


class AdaptiveComboBox(QComboBox):
    """QComboBox с ограничением min-width на узких экранах (800×600)."""

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        if not is_compact_screen():
            return hint
        cap = scaled_dimension(420, ref=800)
        return QSize(min(hint.width(), cap), hint.height())


class ScreenHeader(QWidget):
    menu_clicked = pyqtSignal()
    help_clicked = pyqtSignal()

    def __init__(
        self, title: str, centered: bool = False, show_help: bool = True, parent=None
    ):
        super().__init__(parent)
        self._centered = centered
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)

        self.title = QLabel(title)
        self.title.setObjectName("screenTitle")
        self.title.setFont(QFont(SERIF, 22, QFont.Weight.Bold))

        self.menu_btn = QPushButton()
        self.menu_btn.setObjectName("headerMenuBtn")
        self.menu_btn.setIcon(QIcon(menu_icon().scaled(28, 28)))
        self.menu_btn.setFixedSize(34, 34)
        self.menu_btn.setFlat(True)
        self.menu_btn.clicked.connect(self.menu_clicked.emit)

        self.help_btn = QPushButton()
        self.help_btn.setObjectName("headerHelpBtn")
        self.help_btn.setIcon(QIcon(help_icon().scaled(28, 28)))
        self.help_btn.setFixedSize(34, 34)
        self.help_btn.setFlat(True)
        self.help_btn.clicked.connect(self.help_clicked.emit)
        self.help_btn.setVisible(show_help)

        self.logo = QLabel()
        self.logo.setPixmap(sirs_logo())

        if centered:
            layout.addStretch()
            layout.addWidget(self.title)
            layout.addWidget(self.menu_btn)
            layout.addStretch()
            if show_help:
                layout.addWidget(self.help_btn)
            layout.addWidget(self.logo)
        else:
            layout.addWidget(self.title)
            layout.addWidget(self.menu_btn)
            layout.addStretch()
            if show_help:
                layout.addWidget(self.help_btn)
            layout.addWidget(self.logo)


class StatusFooter(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statusFooter")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 2, 8, 2)
        self.label = QLabel(APP_STATE.footer_text)
        self.label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setFont(QFont(SANS, 10))
        self.label.setStyleSheet("color: white;")
        lay.addWidget(self.label)

    def refresh(self) -> None:
        self.label.setText(APP_STATE.footer_text)


class VideoControlButton(QPushButton):
    """Кнопки панели видео: воспроизведение, перемотка."""

    def __init__(self, icon_pm, *, tooltip: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("videoControlBtn")
        if tooltip:
            self.setToolTip(tooltip)
        side = scaled_dimension(46, ref=600)
        if icon_pm is not None:
            pm = icon_pm
            if isinstance(icon_pm, QIcon):
                pm = icon_pm.pixmap(VIDEO_CTRL_ICON, VIDEO_CTRL_ICON)
            if not pm.isNull():
                self.setIcon(QIcon(pm))
                self.setIconSize(QSize(VIDEO_CTRL_ICON, VIDEO_CTRL_ICON))
        self.setFixedSize(side, side)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)


class GoldenActionButton(QPushButton):
    def __init__(self, text: str, icon_pm=None, parent=None):
        super().__init__(parent)
        icon_only = not (text or "").strip()
        self.setObjectName("goldenIconButton" if icon_only else "goldenButton")
        self.setText(text)
        if icon_pm is not None:
            pm = icon_pm
            if isinstance(icon_pm, QIcon):
                pm = icon_pm.pixmap(ACTION_BTN_ICON, ACTION_BTN_ICON)
            self.setIcon(QIcon(pm))
            if not pm.isNull():
                self.setIconSize(QSize(pm.width(), pm.height()))
        side = 52
        self.setMinimumHeight(side)
        if icon_only:
            self.setFixedSize(side, side)
            self.setSizePolicy(
                QSizePolicy.Policy.Fixed,
                QSizePolicy.Policy.Fixed,
            )
        self.setFont(QFont(SANS, 11, QFont.Weight.Bold))


class SpeakerButton(QPushButton):
    """Кнопка озвучки условия — как в оригинальном СИРС (иконка громкости на сфере)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("audioBtn")
        pm = speaker_icon(SPEAKER_BTN_ICON)
        self.setIcon(QIcon(pm))
        self.setIconSize(pm.size())
        self.setMinimumHeight(SPEAKER_BTN_ICON + 8)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )


class MenuButton(QPushButton):
    def __init__(
        self,
        text: str,
        icon_pm=None,
        *,
        main_menu: bool = False,
        icon_loader=None,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("menuButton")
        self._icon_loader = icon_loader
        self._main_menu = main_menu
        if main_menu:
            self.setText("")
            self._menu_text = text
            self._btn_height = 75
            self.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed,
            )
            self._icon_lbl = QLabel()
            self._icon_lbl.setObjectName("mainMenuButtonIcon")
            self._icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._icon_lbl.setSizePolicy(
                QSizePolicy.Policy.Fixed,
                QSizePolicy.Policy.Fixed,
            )
            self._text_lbl = QLabel(text)
            self._text_lbl.setObjectName("mainMenuButtonText")
            self._text_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._text_lbl.setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Preferred,
            )
            self._content = QWidget()
            self._content.setObjectName("mainMenuButtonContent")
            content_lay = QHBoxLayout(self._content)
            content_lay.setContentsMargins(0, 0, 0, 0)
            content_lay.setSpacing(6)
            content_lay.addWidget(self._icon_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
            content_lay.addWidget(self._text_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
            self._row = QHBoxLayout(self)
            self._row.setContentsMargins(4, 0, 4, 0)
            self._row.setSpacing(0)
            self._row.addStretch(1)
            self._row.addWidget(self._content, 0, Qt.AlignmentFlag.AlignVCenter)
            self._row.addStretch(1)
        else:
            self.setText(f"  {text}")
            if icon_pm is not None:
                side = icon_pm.width() if icon_pm.width() > 0 else scaled_dimension(32, ref=720)
                self.setIcon(QIcon(icon_pm))
                self.setIconSize(QSize(side, side))
            self.setMinimumHeight(scaled_dimension(40, ref=720))
            self.setFont(QFont(SANS, 11))

    def apply_main_menu_scale(self, btn_height: int) -> None:
        if not self._main_menu:
            return
        self._btn_height = max(36, btn_height)
        self._fit_main_menu_content()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._main_menu:
            self._fit_main_menu_content()

    def _fit_main_menu_content(self) -> None:
        if not self._main_menu or self.width() <= 0:
            return
        btn_height = self._btn_height
        max_font_pt = max(9, min(11, round(btn_height * 10 / 75)))
        min_font_pt = 7
        margins = self._row.contentsMargins()
        inner_w = max(24, self.width() - margins.left() - margins.right())
        self._content.setMaximumWidth(inner_w)

        icon_h = max(22, round(btn_height * 34 / 47))
        chosen_pt = min_font_pt
        use_wrap = False

        for _ in range(6):
            icon_w = self._load_main_menu_icon(icon_h)
            spacing = 6
            text_avail = inner_w - icon_w - spacing
            if text_avail < 24:
                icon_h = max(18, icon_h - 4)
                continue

            self._text_lbl.setMaximumWidth(text_avail)
            chosen_pt, use_wrap = self._pick_main_menu_font(
                text_avail, btn_height, max_font_pt, min_font_pt
            )
            if self._text_fits(chosen_pt, text_avail, use_wrap, btn_height):
                break
            icon_h = max(18, icon_h - 4)

        self._text_lbl.setWordWrap(use_wrap)
        self._text_lbl.setStyleSheet(
            "color: #000000; background: transparent; "
            f"font-family: Tahoma, Arial, sans-serif; "
            f"font-weight: bold; font-size: {chosen_pt}pt;"
        )

    def _load_main_menu_icon(self, icon_h: int) -> int:
        if not self._icon_loader:
            return self._icon_lbl.width()
        pm = self._icon_loader(icon_h)
        if pm.isNull():
            return self._icon_lbl.width()
        if pm.height() > 0:
            icon_w = max(icon_h, int(pm.width() * icon_h / pm.height()))
        else:
            icon_w = icon_h
        self._icon_lbl.setPixmap(pm)
        self._icon_lbl.setFixedSize(icon_w, icon_h)
        return icon_w

    def _text_line_width(self, font: QFont) -> int:
        fm = QFontMetrics(font)
        return fm.horizontalAdvance(self._menu_text)

    def _text_fits(
        self, pt: int, text_avail: int, use_wrap: bool, btn_height: int
    ) -> bool:
        font = QFont("Tahoma", pt, QFont.Weight.Bold)
        if not use_wrap:
            return self._text_line_width(font) <= text_avail - 1
        fm = QFontMetrics(font)
        rect = fm.boundingRect(
            0,
            0,
            max(40, text_avail),
            btn_height,
            int(Qt.TextFlag.TextWordWrap),
            self._menu_text,
        )
        return rect.height() <= btn_height - 4 and rect.width() <= text_avail + 1

    def _pick_main_menu_font(
        self,
        text_avail: int,
        btn_height: int,
        max_font_pt: int,
        min_font_pt: int,
    ) -> tuple[int, bool]:
        for pt in range(max_font_pt, min_font_pt - 1, -1):
            font = QFont("Tahoma", pt, QFont.Weight.Bold)
            if self._text_line_width(font) <= text_avail - 1:
                return pt, False
        for pt in range(max_font_pt, min_font_pt - 1, -1):
            if self._text_fits(pt, text_avail, True, btn_height):
                return pt, True
        return min_font_pt, True
