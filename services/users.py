from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USERS_PATH = ROOT / "data" / "users.json"


@dataclass
class UserRecord:
    id: str
    first_name: str
    last_name: str
    group: str
    password: str
    patronymic: str = ""
    age: int = 3
    status: str = "Дошкольник"
    gender: str = "Мужской"
    level: int = 0
    region: str = ""
    city: str = ""
    district: str = ""
    institution: str = ""

    @property
    def display_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def progress_key(self) -> str:
        return self.first_name.strip() or self.display_name.strip() or self.id


DEFAULT_USERS = [
    UserRecord("1", "С", "С", "1", "1"),
    UserRecord("2", "С", "С", "2", "1"),
    UserRecord("3", "С", "С", "3", "1"),
    UserRecord("4", "Ф", "Ф", "1", "1", age=3),
]


def _load_raw() -> list[dict]:
    if not USERS_PATH.exists():
        return [asdict(u) for u in DEFAULT_USERS]
    try:
        data = json.loads(USERS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return [asdict(u) for u in DEFAULT_USERS]


def load_users() -> list[UserRecord]:
    users = []
    for row in _load_raw():
        try:
            users.append(
                UserRecord(
                    id=str(row.get("id", "")),
                    first_name=str(row.get("first_name", "")),
                    last_name=str(row.get("last_name", "")),
                    patronymic=str(row.get("patronymic", "")),
                    group=str(row.get("group", "")),
                    password=str(row.get("password", "1")),
                    age=int(row.get("age", 3)),
                    status=str(row.get("status", "Дошкольник")),
                    gender=str(row.get("gender", "Мужской")),
                    level=int(row.get("level", 0)),
                    region=str(row.get("region", "")),
                    city=str(row.get("city", "")),
                    district=str(row.get("district", "")),
                    institution=str(row.get("institution", "")),
                )
            )
        except (TypeError, ValueError):
            continue
    return users or list(DEFAULT_USERS)


def save_users(users: list[UserRecord]) -> None:
    USERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    USERS_PATH.write_text(
        json.dumps([asdict(u) for u in users], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def add_user(user: UserRecord) -> None:
    users = load_users()
    users.append(user)
    save_users(users)


def next_user_id() -> str:
    users = load_users()
    nums = [int(u.id) for u in users if u.id.isdigit()]
    return str(max(nums, default=0) + 1)


def update_user(user: UserRecord) -> bool:
    users = load_users()
    for i, row in enumerate(users):
        if row.id == user.id:
            users[i] = user
            save_users(users)
            return True
    return False


def delete_user(user_id: str) -> bool:
    users = load_users()
    if len(users) <= 1:
        return False
    removed = next((u for u in users if u.id == user_id), None)
    new_users = [u for u in users if u.id != user_id]
    if len(new_users) == len(users):
        return False
    save_users(new_users)
    if removed:
        _purge_user_progress(removed.progress_key)
    return True


def _purge_user_progress(key: str) -> None:
    if not key:
        return
    from services.lesson_progress import PROGRESS_PATH as LESSON_PATH
    from services.task_type_progress import PROGRESS_PATH as TYPE_PATH
    from services.olympiad_history import _load_all as load_olympiad, _save_all as save_olympiad
    from services.self_work_history import _load as load_selfwork, _save as save_selfwork

    for path in (LESSON_PATH, TYPE_PATH):
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        users = data.get("users", data)
        if isinstance(users, dict) and key in users:
            del users[key]
            if "users" in data:
                data["users"] = users
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    oly = load_olympiad()
    if key in oly:
        del oly[key]
        save_olympiad(oly)

    sw = load_selfwork()
    users_sw = sw.get("users", sw)
    if isinstance(users_sw, dict) and key in users_sw:
        del users_sw[key]
        sw["users"] = users_sw
        save_selfwork(sw)
