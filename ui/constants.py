APP_TITLE = "СИРС-5.1 АСО Словесно-логическое мышление"

BG = "#D2C494"
BG_LIGHT = "#E6D5A7"
TAB_ACTIVE = "#8B7A3A"
TAB_INACTIVE = "#D4C48E"
BORDER = "#6B5A2E"
GOLD_HEADER = "#C5B358"
TEXT = "#000000"
SCROLL_HANDLE = "#00AEEF"

SERIF = "Times New Roman"
SANS = "Segoe UI"
FONT_FALLBACK = "Arial"
FONT_SIZE_PT = 14

GRADE_COLOR_RED = "#CC0000"
GRADE_COLOR_YELLOW = "#D4A017"
GRADE_COLOR_GREEN = "#228B22"


def grade_color(grade: int) -> str:
    """2 — красная, 3 — жёлтая, 4–5 — зелёная (как в оригинальном СИРС)."""
    if grade <= 2:
        return GRADE_COLOR_RED
    if grade == 3:
        return GRADE_COLOR_YELLOW
    return GRADE_COLOR_GREEN
