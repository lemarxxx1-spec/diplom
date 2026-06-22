"""Быстрая проверка импортов, данных и создания окон без зависаний."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

FAILURES: list[str] = []


def check(name: str, fn) -> None:
    t0 = time.perf_counter()
    try:
        fn()
        dt = time.perf_counter() - t0
        if dt > 30.0:
            FAILURES.append(f"{name}: слишком долго ({dt:.1f} с)")
        else:
            print(f"OK  {name} ({dt:.2f}s)")
    except Exception as exc:
        FAILURES.append(f"{name}: {exc}")


def test_imports() -> None:
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    import main  # noqa: F401
    from ui.main_window import MainWindow
    from screens.help_screen import HelpScreen
    from screens.settings_screen import SettingsScreen
    from tasks.self_work_loader import build_self_work_lesson, pool_available
    from tasks.olympiad_loader import load_lesson
    from services.data_loader import load_json, load_help
    from services.users import load_users

    assert load_json("levels.json")
    assert load_json("task_types_preschool.json")
    assert load_json("complexity.json")
    assert load_help()
    assert load_users() is not None
    assert pool_available()
    lesson = load_lesson("1_1")
    assert lesson.tasks
    sw = build_self_work_lesson(["Аналогия"], ["Простые (2)"], 2, user_name="test")
    assert sw.tasks
    assert MainWindow and HelpScreen and SettingsScreen
    app.processEvents()


def test_windows() -> None:
    from PyQt6.QtWidgets import QApplication

    from ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    app.processEvents()
    for idx in range(win.stack.count()):
        win.stack.setCurrentIndex(idx)
        app.processEvents()
    win.close()
    app.processEvents()


def main() -> int:
    print("Smoke test SIRS-Logic")
    check("imports + data", test_imports)
    check("all screens", test_windows)
    if FAILURES:
        print("\nFAIL:")
        for line in FAILURES:
            print(f"  - {line}")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
