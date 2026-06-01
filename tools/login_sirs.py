"""Automate SIRS login: select user from list + password."""
import sys
import time

from pywinauto import Application, Desktop
from pywinauto.keyboard import send_keys

LOGIN = "Ф"
PASSWORD = "1"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    app = Application(backend="uia").connect(path="Logic.exe", timeout=15)
    dlg = app.top_window()
    print("Window:", dlg.window_text())

    # Dump list area deeply
    list_pane = dlg.child_window(title="Выберите себя в списке", control_type="Pane")
    print("\n=== List pane controls ===")
    list_pane.print_control_identifiers(depth=6)

    # Try to find user in list items / data grid / text
    all_texts = []
    for ctrl in dlg.descendants():
        t = ctrl.window_text().strip()
        if t:
            all_texts.append((ctrl.friendly_class_name(), t))
    print("\n=== All visible texts ===")
    for cls, t in all_texts:
        if len(t) < 80:
            print(f"  [{cls}] {t!r}")

    # Click on user row containing Ф
    clicked = False
    for ctrl in dlg.descendants():
        t = ctrl.window_text()
        if t == LOGIN or t.startswith(LOGIN + ",") or LOGIN in t:
            try:
                ctrl.click_input()
                print("Clicked user:", repr(t))
                clicked = True
                break
            except Exception:
                pass

    if not clicked:
        # try typing to search
        search_edits = dlg.descendants(control_type="Edit")
        print(f"Edits found: {len(search_edits)}")
        for i, e in enumerate(search_edits):
            print(f"  Edit[{i}] text={e.window_text()!r}")
        if search_edits:
            search_edits[0].set_focus()
            search_edits[0].set_edit_text(LOGIN)
            time.sleep(0.5)
            send_keys("{ENTER}")
            # click first list item
            for ctrl in dlg.descendants(control_type="ListItem"):
                print("ListItem:", ctrl.window_text())
                ctrl.click_input()
                clicked = True
                break

    time.sleep(0.5)

    # Password field - second edit or in password pane
    pwd_pane = dlg.child_window(title="Введите пароль", control_type="Pane")
    pwd_edits = pwd_pane.descendants(control_type="Edit")
    if not pwd_edits:
        pwd_edits = dlg.descendants(control_type="Edit")
    print(f"\nPassword edits: {len(pwd_edits)}")
    if pwd_edits:
        pwd = pwd_edits[-1]
        pwd.set_focus()
        pwd.set_edit_text(PASSWORD)
        print("Password entered")

    time.sleep(0.5)

    # Click "Начать занятие"
    for btn in dlg.descendants(control_type="Button"):
        txt = btn.window_text()
        if "Начать" in txt or "ойти" in txt:
            btn.click_input()
            print("Clicked:", txt)
            break

    time.sleep(6)
    print("\n=== After login ===")
    for w in Desktop(backend="uia").windows():
        t = w.window_text()
        if "СИРС" in t or "Logic" in t or "Главное" in t:
            print("Window:", repr(t))

    try:
        top = app.top_window()
        print("Top window:", top.window_text())
        top.print_control_identifiers(depth=4)
    except Exception as exc:
        print("Error:", exc)


if __name__ == "__main__":
    main()
