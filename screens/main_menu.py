from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.adaptive import bind_three_row_screen, logic_viewport_scale
from ui.assets import image_path
from ui.icons import (
    exit_menu_icon,
    grades_menu_icon,
    star_menu_icon,
)
from ui.widgets.common import MenuButton, ScreenHeader, StatusFooter

# Подсказки кнопок главного меню — как в Logic.exe (оригинал СИРС-5.1).
MAIN_MENU_TOOLTIPS: dict[str, str] = {
    "olympiad": "Начать курс",
    "self": "Обучение с выбором типа и сложности задачи",
    "diag": "Проверить уровень развития логического мышления",
    "grades": "Ваши результаты",
}

_MENU_OUTER_MARGIN = 10
_MENU_INNER_MARGIN = 10
_MENU_BTN_COUNT = 5

# Logic.exe @ 1024×768: колонки 200 + 247 + 200, фото 155+220 (375 px).
_REF_IMG_W = 200
_REF_CENTER_W = 247
_REF_TOP_H = 155
_REF_BOTTOM_H = 220
_REF_BTN_H = 47  # 375 / 8 в оригинале
_REF_CENTER_MIN = 200  # минимум для длинных подписей кнопок


def _menu_metrics(*, content_w: int | None = None) -> tuple[int, int, int, int, int, int]:
    scale = logic_viewport_scale()
    projected = max(96, round(_REF_IMG_W * scale))
    img_w = projected
    center_min_w = max(_REF_CENTER_MIN, round(_REF_CENTER_W * scale))
    inner = _MENU_INNER_MARGIN * 2
    if content_w is not None and content_w > 0:
        center_min_w = min(center_min_w, max(160, content_w - inner - 144))
        side_budget = content_w - inner - center_min_w
        if side_budget > 0:
            img_w = max(72, min(projected, side_budget // 2))
        else:
            img_w = 72
            center_min_w = max(140, content_w - inner - img_w * 2)
    top_h = max(40, round(_REF_TOP_H * scale))
    bot_h = max(56, round(_REF_BOTTOM_H * scale))
    col_h = top_h + bot_h
    btn_h = max(36, round(col_h / _MENU_BTN_COUNT))
    col_h = btn_h * _MENU_BTN_COUNT
    top_h = max(36, round(col_h * _REF_TOP_H / (_REF_TOP_H + _REF_BOTTOM_H)))
    bot_h = col_h - top_h
    return img_w, center_min_w, top_h, bot_h, col_h, btn_h


class MainMenuScreen(QWidget):
    navigate = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        img_w, center_min_w, top_h, bot_h, col_h, btn_h = _menu_metrics()
        inner = _MENU_INNER_MARGIN
        block_h = col_h + inner * 2

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.header = ScreenHeader("Главное меню", show_help=False)
        self.header.menu_clicked.connect(lambda: self.navigate.emit("admin"))
        lay.addWidget(self.header)

        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(
            _MENU_OUTER_MARGIN,
            _MENU_OUTER_MARGIN,
            _MENU_OUTER_MARGIN,
            _MENU_OUTER_MARGIN,
        )
        body_lay.setSpacing(0)
        body_lay.addStretch(1)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addStretch(1)

        frame = QFrame()
        self._frame = frame
        frame.setObjectName("mainMenuFrame")
        frame.setFrameShape(QFrame.Shape.NoFrame)
        frame.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        frame.setFixedHeight(block_h)

        inner_w = QWidget()
        inner_w.setObjectName("mainMenuInner")
        grid = QGridLayout(inner_w)
        grid.setSpacing(0)
        grid.setContentsMargins(inner, inner, inner, inner)

        left = self._side_column(img_w, col_h, top_h, bot_h, "blocks.png", "girl.png")
        self._left_side = left
        grid.addWidget(left, 0, 0)

        center = QWidget()
        self._center = center
        center.setObjectName("mainMenuCenter")
        center.setFixedHeight(col_h)
        center.setMinimumWidth(center_min_w)
        center.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        center_lay = QVBoxLayout(center)
        center_lay.setSpacing(0)
        center_lay.setContentsMargins(0, 0, 0, 0)
        self._menu_buttons: list[MenuButton] = []
        for key, text, icon_loader in [
            ("olympiad", "Олимпиадная подготовка", lambda px: star_menu_icon(1, px)),
            ("self", "Самостоятельная работа", lambda px: star_menu_icon(2, px)),
            ("diag", "Диагностика", lambda px: star_menu_icon(3, px)),
            ("grades", "Мои оценки", lambda px: grades_menu_icon(px)),
            ("exit", "Выход", lambda px: exit_menu_icon(px)),
        ]:
            btn = MenuButton(text, main_menu=True, icon_loader=icon_loader)
            btn.setFixedHeight(btn_h)
            btn.apply_main_menu_scale(btn_h)
            tip = MAIN_MENU_TOOLTIPS.get(key)
            if tip:
                btn.setToolTip(tip)
            btn.clicked.connect(lambda _=False, k=key: self.navigate.emit(k))
            center_lay.addWidget(btn)
            self._menu_buttons.append(btn)
        grid.addWidget(center, 0, 1)

        right = self._side_column(
            img_w, col_h, top_h, bot_h, "logical_thinking.png", "boy.png"
        )
        self._right_side = right
        grid.addWidget(right, 0, 2)

        grid.setColumnStretch(0, 0)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(2, 0)
        grid.setRowStretch(0, 0)

        frame_lay = QVBoxLayout(frame)
        frame_lay.setContentsMargins(0, 0, 0, 0)
        frame_lay.addWidget(inner_w)

        row.addWidget(frame, stretch=8)
        row.addStretch(1)
        body_lay.addLayout(row)
        body_lay.addStretch(1)
        lay.addWidget(body, stretch=1)

        self.footer = StatusFooter()
        lay.addWidget(self.footer)
        bind_three_row_screen(lay, header_index=0, body_index=1, footer_index=2)

    def _side_column(
        self,
        img_w: int,
        col_h: int,
        top_h: int,
        bot_h: int,
        top_file: str,
        bot_file: str,
    ) -> QWidget:
        box = QWidget()
        box.setObjectName("mainMenuSide")
        box.setFixedSize(img_w, col_h)
        col = QVBoxLayout(box)
        col.setSpacing(0)
        col.setContentsMargins(0, 0, 0, 0)
        top_lbl = self._photo_label(top_file, img_w, top_h)
        bot_lbl = self._photo_label(bot_file, img_w, bot_h)
        col.addWidget(top_lbl)
        col.addWidget(bot_lbl)
        box._photo_labels = (top_lbl, bot_lbl)  # type: ignore[attr-defined]
        box._photo_files = (top_file, bot_file)  # type: ignore[attr-defined]
        return box

    def _update_side_column(self, box: QWidget, img_w: int, top_h: int, bot_h: int) -> None:
        col_h = top_h + bot_h
        box.setFixedSize(img_w, col_h)
        for lbl, filename, height in zip(
            box._photo_labels, box._photo_files, (top_h, bot_h), strict=True
        ):
            lbl.setFixedSize(img_w, height)
            path = image_path(filename)
            if path.exists():
                src = QPixmap(str(path))
                lbl.setPixmap(
                    src.scaled(
                        img_w,
                        height,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )

    def _schedule_menu_sync(self) -> None:
        QTimer.singleShot(0, self._sync_menu_geometry)

    def _sync_menu_geometry(self) -> None:
        if not hasattr(self, "_frame"):
            return
        content_w = self._frame.width()
        if content_w <= 0:
            content_w = max(0, self.width() - _MENU_OUTER_MARGIN * 2)
        if content_w <= 0:
            return
        img_w, center_min_w, top_h, bot_h, col_h, btn_h = _menu_metrics(
            content_w=content_w
        )
        block_h = col_h + _MENU_INNER_MARGIN * 2
        self._frame.setFixedHeight(block_h)
        self._left_side.setFixedHeight(col_h)
        self._right_side.setFixedHeight(col_h)
        self._center.setFixedHeight(col_h)
        self._center.setMinimumWidth(center_min_w)
        self._update_side_column(self._left_side, img_w, top_h, bot_h)
        self._update_side_column(self._right_side, img_w, top_h, bot_h)
        for btn in self._menu_buttons:
            btn.setFixedHeight(btn_h)
            btn.apply_main_menu_scale(btn_h)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._schedule_menu_sync()

    def _photo_label(self, filename: str, width: int, height: int) -> QLabel:
        lbl = QLabel()
        lbl.setObjectName("mainMenuPhoto")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setFixedSize(width, height)
        lbl.setScaledContents(False)
        path = image_path(filename)
        if path.exists():
            src = QPixmap(str(path))
            lbl.setPixmap(
                src.scaled(
                    width,
                    height,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            lbl.setText(filename)
        return lbl

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.footer.refresh()
        self._schedule_menu_sync()
