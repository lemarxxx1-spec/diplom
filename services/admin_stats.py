from __future__ import annotations

from dataclasses import dataclass

from services.lesson_progress import get_user_grades
from services.task_type_progress import _load_all as _load_type_progress
from services.users import UserRecord, load_users


def progress_key(user: UserRecord) -> str:
    """Ключ прогресса в JSON (совпадает с APP_STATE.user_name при входе)."""
    return user.first_name.strip() or user.display_name.strip() or user.id


def list_groups(users: list[UserRecord] | None = None) -> list[str]:
    users = users if users is not None else load_users()
    groups = {u.group.strip() or "—" for u in users}
    return sorted(groups, key=lambda g: (g == "—", g))


def _mean(values: list[int]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)


def _collect_grades(user: UserRecord) -> tuple[list[int], list[int]]:
    key = progress_key(user)
    lesson = list(get_user_grades(key).values())
    type_raw = (_load_type_progress().get("users", {}) or {}).get(key, {}) or {}
    task_types = [int(v) for v in type_raw.values()]
    return lesson, task_types


@dataclass
class StudentStats:
    user: UserRecord
    lesson_count: int
    lesson_avg: float | None
    type_count: int
    type_avg: float | None
    overall_avg: float | None


@dataclass
class GroupStats:
    group: str
    students: list[StudentStats]

    @property
    def student_count(self) -> int:
        return len(self.students)

    @property
    def graded_count(self) -> int:
        return sum(1 for s in self.students if s.overall_avg is not None)

    @property
    def lesson_avg(self) -> float | None:
        vals: list[int] = []
        for s in self.students:
            key = progress_key(s.user)
            vals.extend(get_user_grades(key).values())
        return _mean(vals)

    @property
    def type_avg(self) -> float | None:
        vals: list[int] = []
        users_map = (_load_type_progress().get("users", {}) or {})
        for s in self.students:
            entry = users_map.get(progress_key(s.user), {}) or {}
            vals.extend(int(v) for v in entry.values())
        return _mean(vals)

    @property
    def overall_avg(self) -> float | None:
        vals: list[int] = []
        for s in self.students:
            key = progress_key(s.user)
            vals.extend(get_user_grades(key).values())
            entry = (_load_type_progress().get("users", {}) or {}).get(key, {}) or {}
            vals.extend(int(v) for v in entry.values())
        return _mean(vals)


def student_stats(user: UserRecord) -> StudentStats:
    lesson, task_types = _collect_grades(user)
    lesson_avg = _mean(lesson)
    type_avg = _mean(task_types)
    combined = lesson + task_types
    overall = _mean(combined)
    return StudentStats(
        user=user,
        lesson_count=len(lesson),
        lesson_avg=lesson_avg,
        type_count=len(task_types),
        type_avg=type_avg,
        overall_avg=overall,
    )


def group_stats(group: str, users: list[UserRecord] | None = None) -> GroupStats:
    users = users if users is not None else load_users()
    norm = group.strip() or "—"
    members = [u for u in users if (u.group.strip() or "—") == norm]
    return GroupStats(
        group=norm,
        students=[student_stats(u) for u in members],
    )


def compare_groups(selected_groups: list[str]) -> list[GroupStats]:
    users = load_users()
    result: list[GroupStats] = []
    for name in selected_groups:
        result.append(group_stats(name, users))
    return result


def fmt_avg(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value:.{digits}f}"
