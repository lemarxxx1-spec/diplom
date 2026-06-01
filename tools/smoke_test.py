"""Headless smoke test: create window and close cleanly."""
import sys

from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()
    win.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
