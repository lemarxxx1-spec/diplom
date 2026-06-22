from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SessionState:
    logged_in: bool = False
    user_name: str = ""
    user_last_name: str = ""
    user_patronymic: str = ""
    user_group: str = ""
    user_age: int = 0
    user_status: str = "Дошкольник"
    level_id: int | None = None
    task_types: list[str] = field(default_factory=list)
    complexities: list[str] = field(default_factory=list)
    mode: str = ""  # self | diag
    admin_active: bool = False

    @property
    def student_full_name(self) -> str:
        first = self.user_name.strip()
        last = self.user_last_name.strip()
        if first and last:
            return f"{first} {last}"
        return first or last

    @property
    def student_info_text(self) -> str:
        name = self.student_full_name
        if not name:
            return ""
        group = self.user_group.strip()
        if group:
            return f"{name}, группа {group}"
        return name

    @property
    def status_text(self) -> str:
        if not self.logged_in or not self.user_name:
            return "Вход не выполнен"
        return self.student_info_text or "Вход не выполнен"

    @property
    def footer_text(self) -> str:
        if self.admin_active:
            from services.teacher import load_teacher

            teacher = load_teacher()
            if teacher.last_name.strip() or teacher.first_name.strip():
                return f"Педагог: {teacher.short_name}"
            return "Педагог не зарегистрирован"
        return self.status_text

    @property
    def session_short_name(self) -> str:
        from services.teacher import format_person_short

        if not self.logged_in:
            return ""
        return format_person_short(
            self.user_last_name,
            self.user_name,
            self.user_patronymic,
        )

    def reset_params(self) -> None:
        self.level_id = None
        self.task_types.clear()
        self.complexities.clear()
        self.mode = ""


APP_STATE = SessionState()
