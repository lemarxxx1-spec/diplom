from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SessionState:
    logged_in: bool = False
    user_name: str = ""
    user_age: int = 0
    user_status: str = "Дошкольник"
    level_id: int | None = None
    task_types: list[str] = field(default_factory=list)
    complexities: list[str] = field(default_factory=list)
    mode: str = ""  # self | diag

    @property
    def status_text(self) -> str:
        if not self.logged_in or not self.user_name:
            return "Вход не выполнен"
        return f"{self.user_name}, {self.user_age}"

    def reset_params(self) -> None:
        self.level_id = None
        self.task_types.clear()
        self.complexities.clear()
        self.mode = ""


APP_STATE = SessionState()
