"""Проверка вёрстки при виртуальном экране 800×600 (headless)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

SCREEN_W, SCREEN_H = 800, 600


def _patch_screen(monkey: object | None = None) -> None:
    import ui.adaptive as adaptive

    adaptive.available_screen_size = lambda: (SCREEN_W, SCREEN_H)


def _widget_min_width(widget) -> int:
    return widget.minimumSizeHint().width()


def _check_window(title: str, win) -> list[str]:
    errors: list[str] = []
    geom = win.geometry()
    min_w, min_h = win.minimumWidth(), win.minimumHeight()

    if min_w > SCREEN_W:
        errors.append(f"{title}: min width {min_w} > {SCREEN_W}")
    if min_h > SCREEN_H:
        errors.append(f"{title}: min height {min_h} > {SCREEN_H}")
    if geom.width() > SCREEN_W:
        errors.append(f"{title}: width {geom.width()} > {SCREEN_W}")
    if geom.height() > SCREEN_H:
        errors.append(f"{title}: height {geom.height()} > {SCREEN_H}")
    if geom.x() + geom.width() > SCREEN_W + 2:
        errors.append(f"{title}: right edge off screen")
    if geom.y() + geom.height() > SCREEN_H + 2:
        errors.append(f"{title}: bottom edge off screen")
    return errors


def main() -> int:
    _patch_screen()

    from PyQt6.QtWidgets import QApplication

    from ui.adaptive import apply_adaptive_window, configure_application, effective_min_size
    from ui.main_window import MainWindow
    from screens.animal_grade_dialog import AnimalGradeDialog

    configure_application()
    app = QApplication(sys.argv)

    eff = effective_min_size((1024, 720), SCREEN_W, SCREEN_H)
    if eff != (800, 600):
        print(f"FAIL: effective main min {eff}, expected (800, 600)")
        return 1

    errors: list[str] = []

    win = MainWindow()
    apply_adaptive_window(win)
    win.show()
    app.processEvents()
    win.move(0, 0)
    win.resize(SCREEN_W, SCREEN_H)
    app.processEvents()
    errors.extend(_check_window("MainWindow", win))

    screens = [
        ("login", win.login),
        ("menu", win.menu),
        ("self_wizard", win.self_wizard),
        ("diag_wizard", win.diag_wizard),
        ("olympiad_wizard", win.olympiad_wizard),
        ("olympiad_testing", win.olympiad_testing),
        ("olympiad_results", win.olympiad_results),
        ("results", win.results),
        ("grades", win.grades),
    ]
    for name, widget in screens:
        win.stack.setCurrentWidget(widget)
        widget.updateGeometry()
        app.processEvents()
        hint_w = _widget_min_width(widget)
        if hint_w > SCREEN_W:
            errors.append(f"screen {name}: min width hint {hint_w} > {SCREEN_W}")

    dlg = AnimalGradeDialog(grade=4, parent=win)
    dlg.show()
    app.processEvents()
    errors.extend(_check_window("AnimalGradeDialog", dlg))

    if errors:
        print("FAIL layout checks at 800x600:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("OK: all layout checks passed at 800x600")
    print(f"  MainWindow geometry: {win.geometry().width()}x{win.geometry().height()}")
    print(f"  MainWindow minimum: {win.minimumWidth()}x{win.minimumHeight()}")
    print(f"  Animal dialog geometry: {dlg.geometry().width()}x{dlg.geometry().height()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
