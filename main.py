import sys

from PyQt6.QtWidgets import QApplication

from app_paths import ensure_user_data
from ui.adaptive import configure_application
from ui.constants import APP_TITLE
from ui.icons import prewarm_common_icons
from ui.main_window import MainWindow


def main() -> None:
    ensure_user_data()
    configure_application()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    prewarm_common_icons()
    win = MainWindow()
    win.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
