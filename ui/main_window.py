from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QWidget,
)

from screens.admin_dialog import AdminDialog
from screens.admin_screen import AdminScreen
from screens.admin_teacher_screen import AdminTeacherScreen
from screens.diag_wizard import DiagWizard
from screens.login_screen import LoginScreen
from screens.registration_screen import RegistrationScreen
from screens.main_menu import MainMenuScreen
from screens.grades_screen import GradesScreen
from screens.olympiad_results_screen import OlympiadResultsScreen
from screens.olympiad_testing import OlympiadTestingScreen
from screens.olympiad_wizard import OlympiadWizard
from screens.reports_screen import ReportsScreen
from screens.results_screen import ResultsScreen
from screens.report_params_screen import ReportParamsDialog
from ui.blur_overlay import BlurOverlay
from ui.widgets.common import ScreenHeader
from screens.help_screen import HelpScreen
from screens.self_work_wizard import SelfWorkWizard
from screens.settings_screen import SettingsScreen
from ui.constants import APP_TITLE
from ui.adaptive import set_expanding
from ui.state import APP_STATE
from ui.styles import load_stylesheet, window_title
from services.session import get_session, olympiad_grade
from services.lesson_progress import save_session_grade
from services.olympiad_history import save_attempt
from services.task_type_progress import save_session_task_types
from services.settings import load_settings
from tasks.self_work_loader import build_self_work_lesson, count_matching, pool_available


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(window_title("Вход"))
        self.setStyleSheet(load_stylesheet())

        self.stack = QStackedWidget()
        set_expanding(self.stack)
        self.setCentralWidget(self.stack)

        self.login = LoginScreen()
        self.registration = RegistrationScreen()
        self.menu = MainMenuScreen()
        self.self_wizard = SelfWorkWizard()
        self.diag_wizard = DiagWizard()
        self.olympiad_wizard = OlympiadWizard()
        self.olympiad_testing = OlympiadTestingScreen()
        self.olympiad_results = OlympiadResultsScreen()
        self.results = ResultsScreen()
        self.reports = ReportsScreen()
        self.grades = GradesScreen()
        self.help = HelpScreen()
        self.settings = SettingsScreen()
        self.admin_teacher = AdminTeacherScreen()
        self.admin = AdminScreen()
        self._admin_back: str = "login"

        for w in (
            self.login,
            self.registration,
            self.menu,
            self.admin_teacher,
            self.admin,
            self.self_wizard,
            self.diag_wizard,
            self.olympiad_wizard,
            self.olympiad_testing,
            self.olympiad_results,
            self.results,
            self.reports,
            self.grades,
            self.help,
            self.settings,
        ):
            self.stack.addWidget(w)

        self._wire()
        self._wire_global_headers()
        self.go_login()

    def _wire(self) -> None:
        self.login.logged_in.connect(self.go_menu)
        self.login.registration_requested.connect(self.go_registration)
        self.login.admin_requested.connect(self._on_login_admin)
        self.registration.registered.connect(self.go_login)
        self.registration.cancelled.connect(self.go_login)
        self.menu.navigate.connect(self._on_menu)
        self.self_wizard.finished.connect(self.go_testing)
        self.self_wizard.back_to_menu.connect(self.go_menu)
        self.diag_wizard.start_requested.connect(self.go_diag_testing)
        self.diag_wizard.show_results.connect(self.go_results)
        self.diag_wizard.back_to_menu.connect(self.go_menu)
        self.olympiad_wizard.start_requested.connect(self.go_olympiad_testing)
        self.olympiad_wizard.back_to_menu.connect(self.go_menu)
        self.olympiad_testing.back_requested.connect(self.go_menu)
        self.olympiad_testing.session_finished.connect(self._on_olympiad_session_finished)
        self.olympiad_results.back_requested.connect(self.go_menu)
        self.olympiad_results.reports_requested.connect(lambda: self.go_reports("olympiad"))
        self.results.reports_requested.connect(lambda: self.go_reports("diag"))
        self._report_back_target = "reports"
        self.reports.params_requested.connect(self._open_report_params)
        self.results.back_requested.connect(self.go_menu)
        self.reports.back_requested.connect(self._on_reports_back)
        self.grades.back_requested.connect(self.go_menu)
        self.grades.params_requested.connect(
            lambda wt, rn, kr: self._open_report_params(wt, rn, kr, from_grades=True)
        )
        self.admin_teacher.continue_requested.connect(self.go_admin)
        self.admin_teacher.back_requested.connect(self._on_admin_teacher_back)
        self.admin.back_requested.connect(self._on_admin_back)
        self.help.closed.connect(self._on_help_closed)
        self.settings.closed.connect(self._on_settings_closed)

    def _wire_global_headers(self) -> None:
        self._help_back: QWidget | None = None
        self._settings_back: QWidget | None = None
        for widget in (
            self.registration,
            self.self_wizard,
            self.diag_wizard,
            self.olympiad_wizard,
        ):
            header = getattr(widget, "header", None)
            if isinstance(header, ScreenHeader):
                header.help_clicked.connect(self._open_help_from)

    def _open_help_from(self) -> None:
        sender = self.sender()
        parent = sender.parent() if sender else None
        while parent is not None and parent not in (
            self.registration,
            self.self_wizard,
            self.diag_wizard,
            self.olympiad_wizard,
        ):
            parent = parent.parent()
        self._help_back = parent if isinstance(parent, QWidget) else self.stack.currentWidget()
        self.go_help()

    def _on_help_closed(self) -> None:
        back = self._help_back
        self._help_back = None
        if back is self.login or (back is None and not APP_STATE.logged_in):
            self.go_login()
        elif back is self.menu or back is None:
            self.go_menu()
        elif isinstance(back, QWidget) and self.stack.indexOf(back) >= 0:
            self.stack.setCurrentWidget(back)
        else:
            self.go_menu() if APP_STATE.logged_in else self.go_login()

    def _on_settings_closed(self) -> None:
        back = self._settings_back or self.login
        self._settings_back = None
        if back is self.login:
            self.go_login()
        elif back is self.menu and APP_STATE.logged_in:
            self.go_menu()
        else:
            self.go_login()

    def go_help(self) -> None:
        self._set(self.help, "Справка")

    def go_settings(self, *, back: QWidget | None = None) -> None:
        self._settings_back = back or self.stack.currentWidget()
        self.settings.reload()
        self._set(self.settings, "Настройки")

    def _on_reports_back(self) -> None:
        work_type = getattr(self.reports, "current_work_type", "diag")
        if work_type == "olympiad":
            self.go_olympiad_results()
            return
        if work_type == "diag":
            self.go_results()
            return
        self.go_menu()

    def _set(self, widget: QWidget, title_suffix: str) -> None:
        self.stack.setCurrentWidget(widget)
        self.setWindowTitle(window_title(title_suffix))

    def go_login(self) -> None:
        APP_STATE.admin_active = False
        APP_STATE.logged_in = False
        APP_STATE.user_name = ""
        APP_STATE.user_last_name = ""
        APP_STATE.user_patronymic = ""
        APP_STATE.user_group = ""
        APP_STATE.user_age = 0
        APP_STATE.reset_params()
        self.login.reset()
        self.stack.setCurrentWidget(self.login)
        self.setWindowTitle(window_title("Вход"))

    def go_registration(self) -> None:
        self.registration.reset()
        self._set(self.registration, "Регистрация")

    def _on_login_admin(self) -> None:
        self._open_admin("login")

    def _open_admin(self, back_target: str) -> None:
        dlg = AdminDialog(self)
        if dlg.exec() and dlg.check_password():
            self._admin_back = back_target
            self.go_admin_teacher()
        elif dlg.result():
            QMessageBox.warning(self, "Администрирование", "Неверный пароль.")

    def go_admin_teacher(self) -> None:
        APP_STATE.admin_active = True
        self.admin_teacher.refresh()
        self._set(self.admin_teacher, "Администрирование — педагог")

    def go_admin(self) -> None:
        APP_STATE.admin_active = True
        self.admin.refresh()
        self._set(self.admin, "Администрирование")

    def _on_admin_teacher_back(self) -> None:
        APP_STATE.admin_active = False
        if self._admin_back == "menu" and APP_STATE.logged_in:
            self.go_menu()
        else:
            self.go_login()

    def _on_admin_back(self) -> None:
        APP_STATE.admin_active = False
        if self._admin_back == "menu" and APP_STATE.logged_in:
            self.go_menu()
        else:
            self.go_login()

    def go_menu(self) -> None:
        APP_STATE.admin_active = False
        if not APP_STATE.logged_in:
            self.go_login()
            return
        self.menu.footer.refresh()
        self._set(self.menu, "Главное меню")

    def go_self(self) -> None:
        self.self_wizard.reset()
        self._set(self.self_wizard, "Выбор параметров для тестирования")

    def go_diag(self) -> None:
        self.diag_wizard.reset()
        self._set(self.diag_wizard, "Выбор параметров для тестирования")

    def go_olympiad(self) -> None:
        self._set(self.olympiad_wizard, "Выбор параметров для тестирования")

    def go_olympiad_testing(self, lesson_id: str) -> None:
        if lesson_id.startswith("5_"):
            self.go_diag_testing(lesson_id)
            return
        mode = "training" if lesson_id.startswith("4_") else "olympiad"
        self.olympiad_testing.start_lesson(lesson_id, mode=mode)
        self._set(self.olympiad_testing, "Тестирование по Олимпиадной подготовке")

    def _save_session_results(self, session) -> None:
        if not session:
            return
        if session.lesson_id and session.mode in ("olympiad", "training", "diag"):
            grade = olympiad_grade(session)
            save_session_grade(APP_STATE.user_name, session.lesson_id, grade)
        if session.mode in ("olympiad", "training", "diag"):
            save_attempt(APP_STATE.user_name, session)
        if session.mode in ("self", "diag") and session.answers:
            save_session_task_types(APP_STATE.user_name, session)

    def _on_olympiad_session_finished(self) -> None:
        session = get_session()
        if APP_STATE.mode == "diag":
            self._save_session_results(session)
            self.go_results()
            return
        if APP_STATE.mode == "self":
            self._save_session_results(session)
            QMessageBox.information(
                self,
                APP_TITLE,
                "Самостоятельная работа завершена.",
            )
            self.go_menu()
            return
        grade = olympiad_grade(session) if session else 2
        self._save_session_results(session)
        QMessageBox.information(
            self,
            APP_TITLE,
            f"Поздравляем с успешным завершением тестирования!\nВаша оценка: {grade}.",
        )
        self.go_olympiad_results()

    def go_olympiad_results(self) -> None:
        self.olympiad_results.refresh()
        self._set(self.olympiad_results, "Результаты по Олимпиадной подготовке")

    def go_diag_testing(self, lesson_id: str) -> None:
        self.olympiad_testing.start_lesson(lesson_id, mode="diag")
        self._set(self.olympiad_testing, "Тестирование по Диагностике")

    def go_testing(self) -> None:
        settings = load_settings()
        count = settings.get("tasks_in_self_work", 3)
        lesson = build_self_work_lesson(
            APP_STATE.task_types,
            APP_STATE.complexities,
            count,
            user_name=APP_STATE.user_name,
        )
        if not lesson.tasks:
            if not pool_available():
                msg = (
                    "Задачи не загружены.\n\n"
                    "Запустите экспорт:\n"
                    "python tools/export_all_sirs_preschool.py"
                )
            else:
                n = count_matching(
                    APP_STATE.task_types,
                    APP_STATE.complexities,
                )
                msg = (
                    f"Для выбранных параметров нет задач (найдено: {n}).\n\n"
                    "Например, для «Различие» нет уровня «Самые простые» — "
                    "выберите «Простые» или «Сложные»."
                )
            QMessageBox.warning(self, "Самостоятельная работа", msg)
            self.go_self()
            return
        self.olympiad_testing.start_lesson_object(lesson, mode="self")
        self._set(
            self.olympiad_testing,
            "Тестирование по Самостоятельной работе - без авто-выбора",
        )

    def go_results(self) -> None:
        self.results.refresh()
        self._set(self.results, "Результаты по Диагностике")

    def go_grades(self) -> None:
        self.grades.refresh()
        self._set(self.grades, "Мои оценки")

    def go_reports(self, work_type: str | None = None) -> None:
        if work_type and hasattr(self.reports, "set_work_type"):
            try:
                self.reports.set_work_type(work_type)  # type: ignore[attr-defined]
            except Exception:
                pass
        self._set(self.reports, "Выбор отчета")

    def _open_report_params(
        self,
        work_type: str,
        report_name: str,
        kind_is_report: bool,
        *,
        from_grades: bool = False,
    ) -> None:
        self._report_back_target = "grades" if from_grades else "reports"
        overlay = BlurOverlay(self.stack, self)
        overlay.show()
        QTimer.singleShot(0, overlay.refresh)
        dlg = ReportParamsDialog(self)
        dlg.setWindowTitle(window_title("Выбор параметров для отчета"))
        dlg.configure(
            work_type=work_type,
            report_name=report_name,
            kind_is_report=kind_is_report,
        )
        try:
            dlg.exec()
        finally:
            overlay.close()
            overlay.deleteLater()

    def _on_menu(self, key: str) -> None:
        if key == "olympiad":
            self.go_olympiad()
        elif key == "self":
            self.go_self()
        elif key == "diag":
            self.go_diag()
        elif key == "exit":
            self.go_login()
        elif key == "admin":
            self._open_admin("menu")
        elif key == "grades":
            self.go_grades()
