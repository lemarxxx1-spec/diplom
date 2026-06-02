"""Адаптивная геометрия интерфейса (аналог grid sticky + weight в Tkinter)."""
from __future__ import annotations

import sys
from typing import Iterable, Sequence

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLayout,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

DEFAULT_WIDTH_RATIO = 0.7
DEFAULT_HEIGHT_RATIO = 0.7
DEFAULT_MIN_SIZE = (1024, 768)

# Logic.exe: окно 1024×768, клиент ~1024×729 (замер).
ORIGINAL_WINDOW_SIZE = (1024, 768)


def set_dpi_awareness() -> None:
    """Windows: Per-Monitor DPI V2 — без размытия на экранах с высоким DPI."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def configure_application() -> None:
    """Вызывать до QApplication."""
    set_dpi_awareness()
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )


def available_screen_size() -> tuple[int, int]:
    screen = QGuiApplication.primaryScreen()
    if screen is None:
        return 1280, 800
    rect = screen.availableGeometry()
    return rect.width(), rect.height()


def is_compact_screen() -> bool:
    """Экран меньше эталонного минимума (1024×768), напр. 800×600."""
    screen_w, screen_h = available_screen_size()
    return screen_w < DEFAULT_MIN_SIZE[0] or screen_h < DEFAULT_MIN_SIZE[1]


def logic_viewport_scale() -> float:
    """Масштаб UI как в Logic.exe: 1.0 на 1024×768, меньше на маленьких экранах."""
    screen_w, screen_h = available_screen_size()
    return min(
        1.0,
        screen_w / ORIGINAL_WINDOW_SIZE[0],
        screen_h / ORIGINAL_WINDOW_SIZE[1],
    )


def viewport_scale(*, ref_width: int = 1024, ref_height: int = 768) -> float:
    """Коэффициент масштабирования декоративных элементов под текущий экран."""
    screen_w, screen_h = available_screen_size()
    return min(1.0, screen_w / ref_width, screen_h / ref_height)


def scaled_size(base_width: int, base_height: int) -> tuple[int, int]:
    scale = viewport_scale()
    width = max(72, int(base_width * scale))
    height = max(56, int(base_height * scale))
    return width, height


def scaled_column_widths(widths: list[int | None]) -> list[int | None]:
    """Масштабирует фиксированные ширины колонок таблицы под экран."""
    scale = viewport_scale()
    result: list[int | None] = []
    for width in widths:
        if width is None:
            result.append(None)
        else:
            result.append(max(24, int(width * scale)))
    return result


def scaled_dimension(base: int, *, ref: int = 720) -> int:
    _, screen_h = available_screen_size()
    return max(8, int(base * min(1.0, screen_h / ref)))


def effective_min_size(
    requested: tuple[int, int],
    screen_w: int | None = None,
    screen_h: int | None = None,
) -> tuple[int, int]:
    """Минимальный размер окна не больше доступной области экрана."""
    if screen_w is None or screen_h is None:
        screen_w, screen_h = available_screen_size()
    req_w, req_h = requested
    return min(req_w, screen_w), min(req_h, screen_h)


def adaptive_geometry(
    width_ratio: float = DEFAULT_WIDTH_RATIO,
    height_ratio: float = DEFAULT_HEIGHT_RATIO,
) -> tuple[int, int, int, int]:
    """Размер и позиция окна: 70% экрана по центру (как в эталонном алгоритме)."""
    screen_w, screen_h = available_screen_size()
    if is_compact_screen():
        width_ratio = max(width_ratio, 0.98)
        height_ratio = max(height_ratio, 0.98)
    width = min(max(400, int(screen_w * width_ratio)), screen_w)
    height = min(max(300, int(screen_h * height_ratio)), screen_h)
    x = max(0, (screen_w - width) // 2)
    y = max(0, (screen_h - height) // 2)
    return width, height, x, y


def apply_adaptive_window(
    window: QWidget,
    *,
    width_ratio: float = DEFAULT_WIDTH_RATIO,
    height_ratio: float = DEFAULT_HEIGHT_RATIO,
    min_size: tuple[int, int] = DEFAULT_MIN_SIZE,
) -> None:
    screen_w, screen_h = available_screen_size()
    eff_min = effective_min_size(min_size, screen_w, screen_h)
    width, height, x, y = adaptive_geometry(width_ratio, height_ratio)
    width = max(eff_min[0], min(width, screen_w))
    height = max(eff_min[1], min(height, screen_h))
    if width >= screen_w:
        width = screen_w
        x = 0
    if height >= screen_h:
        height = screen_h
        y = 0
    window.setMinimumSize(*eff_min)
    window.resize(width, height)
    window.move(x, y)


def apply_logic_window(window: QWidget) -> None:
    """Размер и позиция окна как у Logic.exe: 1024×768 по центру экрана."""
    screen_w, screen_h = available_screen_size()
    width = min(ORIGINAL_WINDOW_SIZE[0], screen_w)
    height = min(ORIGINAL_WINDOW_SIZE[1], screen_h)
    compact_min = effective_min_size((800, 600), screen_w, screen_h)
    window.setMinimumSize(
        min(compact_min[0], width),
        min(compact_min[1], height),
    )
    window.resize(width, height)
    window.move(max(0, (screen_w - width) // 2), max(0, (screen_h - height) // 2))


def horizontal_scroll_row(content: QWidget, *, row_height: int | None = None) -> QScrollArea:
    """Горизонтальная прокрутка для одной строки кнопок (без обрезки по высоте)."""
    scroll = QScrollArea()
    scroll.setWidget(content)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setMinimumWidth(0)
    scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    content.setMinimumWidth(0)
    height = row_height or scaled_dimension(56, ref=720)
    scroll.setMinimumHeight(height)
    scroll.setMaximumHeight(height)
    return scroll


def action_group_box(title: str, buttons: Sequence[QWidget]) -> QGroupBox:
    """Группа «Управление результатами»: заголовок + прокручиваемый ряд кнопок."""
    group = QGroupBox(title)
    outer = QVBoxLayout(group)
    outer.setContentsMargins(8, 6, 8, 8)
    outer.setSpacing(2)

    row_widget = QWidget()
    row = QHBoxLayout(row_widget)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(6)
    for button in buttons:
        row.addWidget(button)

    outer.addWidget(horizontal_scroll_row(row_widget))
    return group


def set_expanding(
    widget: QWidget,
    *,
    horizontal: bool = True,
    vertical: bool = True,
) -> None:
    """sticky='nsew' — виджет растягивается внутри ячейки."""
    h = (
        QSizePolicy.Policy.Expanding
        if horizontal
        else QSizePolicy.Policy.Preferred
    )
    v = (
        QSizePolicy.Policy.Expanding
        if vertical
        else QSizePolicy.Policy.Preferred
    )
    widget.setSizePolicy(h, v)


def configure_grid_weights(
    grid: QGridLayout,
    *,
    column_weights: Sequence[int] | None = None,
    row_weights: Sequence[int] | None = None,
) -> None:
    """columnconfigure/rowconfigure(weight=...) в терминах Qt."""
    if column_weights:
        for col, weight in enumerate(column_weights):
            grid.setColumnStretch(col, weight)
    if row_weights:
        for row, weight in enumerate(row_weights):
            grid.setRowStretch(row, weight)


def configure_vertical_weights(layout: QVBoxLayout, weights: Sequence[int]) -> None:
    for index, weight in enumerate(weights):
        layout.setStretch(index, weight)


def bind_screen_sections(
    layout: QVBoxLayout,
    *,
    header_indices: Iterable[int] = (),
    body_indices: Iterable[int] = (),
    footer_indices: Iterable[int] = (),
) -> None:
    """
    Типовой экран: шапка (weight=0), рабочая область (weight=1), низ (weight=0).
    Индексы — позиции addWidget/addLayout в QVBoxLayout.
    """
    header = set(header_indices)
    body = set(body_indices)
    footer = set(footer_indices)
    for i in range(layout.count()):
        if i in body:
            layout.setStretch(i, 1)
        elif i in header or i in footer:
            layout.setStretch(i, 0)
        else:
            layout.setStretch(i, 0)


def bind_three_row_screen(
    layout: QVBoxLayout,
    *,
    header_index: int = 0,
    body_index: int = 1,
    footer_index: int = 2,
) -> None:
    """Шапка / контент / статус — стандартная схема большинства экранов."""
    bind_screen_sections(
        layout,
        header_indices=(header_index,),
        body_indices=(body_index,),
        footer_indices=(footer_index,),
    )


def make_layout_expanding(layout: QLayout) -> None:
    if isinstance(layout, QVBoxLayout):
        for i in range(layout.count()):
            layout.setStretch(i, 1)
    elif isinstance(layout, QGridLayout):
        configure_grid_weights(
            layout,
            column_weights=[1] * layout.columnCount(),
            row_weights=[1] * layout.rowCount(),
        )
