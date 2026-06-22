from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class TaskAnswer:
    task_id: int
    task_type: str
    selected: str
    correct: str
    is_correct: bool
    time_sec: int
    complexity: str = "Самые простые"


@dataclass
class TestSession:
    mode: str
    level: int
    task_types: list[str]
    answers: list[TaskAnswer] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)
    total_time_sec: int = 0
    lesson_id: str = ""

    @property
    def score(self) -> int:
        return sum(1 for a in self.answers if a.is_correct)

    @property
    def total(self) -> int:
        return len(self.answers)


CURRENT_SESSION: TestSession | None = None


def start_session(
    mode: str,
    level: int,
    task_types: list[str],
    *,
    lesson_id: str = "",
) -> TestSession:
    global CURRENT_SESSION
    CURRENT_SESSION = TestSession(
        mode=mode,
        level=level,
        task_types=task_types,
        lesson_id=lesson_id,
    )
    return CURRENT_SESSION


def finish_session(total_time_sec: int) -> None:
    if CURRENT_SESSION is not None:
        CURRENT_SESSION.total_time_sec = total_time_sec


def olympiad_grade(session: TestSession) -> int:
    if not session.answers:
        return 2
    pct = session.score / len(session.answers) * 100
    if pct >= 100:
        return 5
    if pct >= 75:
        return 4
    if pct >= 50:
        return 3
    if pct >= 25:
        return 2
    return 2


def olympiad_efficiency(session: TestSession) -> str:
    if not session.answers:
        return "0"
    pct = session.score / len(session.answers) * 100
    return f"{pct * 0.7576:.2f}".replace(".", ",")


def attempt_efficiency(session: TestSession) -> str:
    """Эффективность для вкладки «Прошлые попытки» (как в оригинальном СИРС)."""
    if not session.answers or session.total_time_sec <= 0:
        return "0"
    val = session.score * 2 / session.total_time_sec * (100 / 0.35)
    return f"{val:.2f}".replace(".", ",")


def session_correct_pct(session: TestSession) -> int:
    if not session.answers:
        return 0
    return int(session.score / len(session.answers) * 100)


def record_answer(answer: TaskAnswer) -> None:
    if CURRENT_SESSION is not None:
        CURRENT_SESSION.answers.append(answer)


def get_session() -> TestSession | None:
    return CURRENT_SESSION
