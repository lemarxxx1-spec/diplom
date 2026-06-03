from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEACHER_PATH = ROOT / "data" / "teacher.json"


@dataclass
class TeacherProfile:
    last_name: str = ""
    first_name: str = ""
    patronymic: str = ""

    @property
    def short_name(self) -> str:
        return format_person_short(self.last_name, self.first_name, self.patronymic)


def format_person_short(last_name: str, first_name: str, patronymic: str = "") -> str:
    """Фамилия И.О. — например, Иванов В.В."""
    ln = last_name.strip()
    fi = first_name.strip()[:1].upper() if first_name.strip() else ""
    pi = patronymic.strip()[:1].upper() if patronymic.strip() else ""
    if not ln and not fi:
        return "—"
    if not ln:
        return first_name.strip()
    if fi and pi:
        return f"{ln} {fi}.{pi}."
    if fi:
        return f"{ln} {fi}."
    return ln


def load_teacher() -> TeacherProfile:
    if not TEACHER_PATH.exists():
        return TeacherProfile()
    try:
        raw = json.loads(TEACHER_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return TeacherProfile()
    return TeacherProfile(
        last_name=str(raw.get("last_name", "")),
        first_name=str(raw.get("first_name", "")),
        patronymic=str(raw.get("patronymic", "")),
    )


def save_teacher(profile: TeacherProfile) -> None:
    TEACHER_PATH.parent.mkdir(parents=True, exist_ok=True)
    TEACHER_PATH.write_text(
        json.dumps(asdict(profile), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
