"""Inspect SIRS Logic 'Оценка животными' (TResultToChildForm)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

from pywinauto import Application, Desktop
from pywinauto.keyboard import send_keys

LOGIN = "Ф"
PASSWORD = "1"
LOGIC = Path(r"E:\SIRS 5.1 - Logic\sirs\Logic.exe")


def dump_window(w, depth: int = 5) -> None:
    try:
        w.print_control_identifiers(depth=depth)
    except Exception as exc:
        print("dump error:", exc)


def find_and_click(parent, text_part: str) -> bool:
    for ctrl in parent.descendants():
        t = (ctrl.window_text() or "").strip()
        if text_part.lower() in t.lower():
            try:
                ctrl.click_input()
                print("clicked:", repr(t), ctrl.friendly_class_name())
                return True
            except Exception as exc:
                print("click failed:", repr(t), exc)
    return False


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if not LOGIC.exists():
        print("Logic.exe not found:", LOGIC)
        return

    app = Application(backend="win32").start(str(LOGIC), timeout=30)
    time.sleep(3)

    dlg = app.top_window()
    print("Top:", dlg.window_text())

    # login
    for ctrl in dlg.descendants():
        t = ctrl.window_text()
        if t == LOGIN or (LOGIN in t and len(t) < 20):
            try:
                ctrl.click_input()
                print("user:", repr(t))
                break
            except Exception:
                pass

    time.sleep(0.5)
    edits = dlg.descendants(class_name="TEdit")
    if edits:
        edits[-1].set_focus()
        edits[-1].set_edit_text(PASSWORD)
        print("password set")

    time.sleep(0.5)
    find_and_click(dlg, "Начать")
    time.sleep(4)

    top = app.top_window()
    print("\nAfter login:", top.window_text())
    dump_window(top, 3)

    # Main menu -> Olympiad
    if not find_and_click(top, "Олимпиадная"):
        print("Olympiad button not found")
        return
    time.sleep(2)

    wiz = app.top_window()
    print("\nWizard:", wiz.window_text())
    dump_window(wiz, 4)

    # Select first lesson and start if possible
    find_and_click(wiz, "Далее")
    time.sleep(1)
    find_and_click(wiz, "Начать")
    time.sleep(1)
    find_and_click(wiz, "Да")
    time.sleep(2)

    test = app.top_window()
    print("\nTesting:", test.window_text())

    # Finish quickly - click through answers or exit
    for ctrl in test.descendants():
        t = (ctrl.window_text() or "").strip()
        if t in {"1", "2", "3", "4"}:
            try:
                ctrl.click_input()
                time.sleep(0.2)
            except Exception:
                pass

    find_and_click(test, "Заверш")
    time.sleep(1)
    find_and_click(test, "Да")
    time.sleep(2)

    res = app.top_window()
    print("\nResults:", res.window_text())
    dump_window(res, 5)

    if find_and_click(res, "живот"):
        time.sleep(2)
        child = app.top_window()
        print("\nAnimal grade form:", child.window_text())
        dump_window(child, 6)

        out = Path(__file__).resolve().parent / "_animal_form_dump.txt"
        with out.open("w", encoding="utf-8") as fh:
            for ctrl in child.descendants():
                t = (ctrl.window_text() or "").strip()
                cls = ctrl.friendly_class_name()
                rect = ""
                try:
                    r = ctrl.rectangle()
                    rect = f"{r.width()}x{r.height()}"
                except Exception:
                    pass
                if t or "Image" in cls or "Static" in cls:
                    fh.write(f"[{cls}] {rect} {t!r}\n")
        print("Saved dump to", out)

    print("\nDone. Close Logic manually if still open.")


if __name__ == "__main__":
    main()
