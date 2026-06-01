from __future__ import annotations

from pathlib import Path

from ui.constants import grade_color

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "grades" / "animals"

# Первое видео из DefaultVideo/{оценка}/1.avi в оригинальной БД SIRS.
GRADE_VIDEO_FILES = {
    2: "grade_2.avi",
    3: "grade_3.avi",
    4: "grade_4.avi",
    5: "grade_5.avi",
}

GRADE_POSTER_FILES = {
    2: "grade_2.png",
    3: "grade_3.png",
    4: "grade_4.png",
    5: "grade_5.png",
}


def normalize_grade(grade: int | None) -> int:
    if grade is None:
        return 2
    return max(2, min(5, int(grade)))


def animal_video_path(grade: int | None) -> Path | None:
    grade = normalize_grade(grade)
    path = ASSETS_DIR / GRADE_VIDEO_FILES[grade]
    return path if path.is_file() else None


def animal_poster_path(grade: int | None) -> Path | None:
    grade = normalize_grade(grade)
    path = ASSETS_DIR / GRADE_POSTER_FILES[grade]
    return path if path.is_file() else None


def animal_grade_title(grade: int | None) -> str:
    grade = normalize_grade(grade)
    return f"Оценка: {grade}"


def animal_grade_color(grade: int | None) -> str:
    return grade_color(normalize_grade(grade))
