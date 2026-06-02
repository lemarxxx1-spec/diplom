import sys

from PyQt6.QtWidgets import QApplication

from ui.adaptive import configure_application
from ui.main_window import MainWindow


def main() -> None:
    configure_application()
    app = QApplication(sys.argv)
    app.setApplicationName("СИРС-5.1 АСО Словесно-логическое мышление")
    win = MainWindow()
    win.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
