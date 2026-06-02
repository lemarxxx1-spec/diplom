"""
Сборка ПЗ через Microsoft Word COM (без python-docx).
Запуск: python tools/generate_pz_com.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.generate_pz import (  # noqa: E402
    META,
    OUT_DIR,
    OUT_DOC,
    OUT_DOCX,
    _make_figures,
    _read_snippet,
)

WD_ALIGN_CENTER = 1
WD_ALIGN_JUSTIFY = 3
WD_ALIGN_LEFT = 0
WD_LINE_SPACE_1_5 = 1
WD_COLLAPSE_END = 0
WD_FORMAT_DOCX = 16
WD_FORMAT_DOC = 0
WD_BREAK_PAGE = 7


def _wd_app():
    import win32com.client  # type: ignore

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    return word


def _end_range(doc):
    rng = doc.Content
    rng.Collapse(WD_COLLAPSE_END)
    return rng


def _apply_para_fmt(para, *, center: bool = False, indent: float = 1.25) -> None:
    pf = para.Format
    pf.Alignment = WD_ALIGN_CENTER if center else WD_ALIGN_JUSTIFY
    pf.LineSpacingRule = WD_LINE_SPACE_1_5
    pf.FirstLineIndent = 0 if center else indent * 28.35  # см → pt approx (1 см ≈ 28.35 pt in Word uses points: 1.25cm = 35.4)
    if not center and indent:
        pf.FirstLineIndent = 35.4
    pf.SpaceAfter = 0


def _add_text(doc, text: str, *, bold: bool = False, center: bool = False, size: int = 14, indent: bool = True) -> None:
    rng = _end_range(doc)
    rng.Font.Name = "Times New Roman"
    rng.Font.Size = size
    rng.Font.Bold = bold
    rng.ParagraphFormat.Alignment = WD_ALIGN_CENTER if center else WD_ALIGN_JUSTIFY
    rng.ParagraphFormat.LineSpacingRule = WD_LINE_SPACE_1_5
    rng.ParagraphFormat.FirstLineIndent = 0 if (center or not indent) else 35.4
    rng.InsertAfter(text)
    rng.InsertParagraphAfter()


def _page_break(doc) -> None:
    rng = _end_range(doc)
    rng.InsertBreak(WD_BREAK_PAGE)


def _add_heading(doc, text: str, level: int = 1) -> None:
    size = 16 if level == 1 else 14
    rng = _end_range(doc)
    rng.Style = doc.Styles(f"Heading {level}")
    rng.Font.Name = "Times New Roman"
    rng.Font.Size = size
    rng.Font.Bold = True
    rng.InsertAfter(text)
    rng.InsertParagraphAfter()


def _add_picture(doc, path: Path, caption: str, fig_no: int) -> None:
    if path.exists():
        rng = _end_range(doc)
        rng.InlineShapes.AddPicture(str(path.resolve()))
        rng.InsertParagraphAfter()
        p = doc.Paragraphs(doc.Paragraphs.Count)
        p.Alignment = WD_ALIGN_CENTER
    _add_text(doc, f"Рисунок {fig_no} – {caption}", center=True, indent=False)


def _add_table(doc, headers: list[str], rows: list[list[str]]) -> None:
    rng = _end_range(doc)
    tbl = doc.Tables.Add(rng, 1 + len(rows), len(headers))
    tbl.Style = "Table Grid"
    for c, h in enumerate(headers, start=1):
        tbl.Cell(1, c).Range.Text = h
    for r, row in enumerate(rows, start=2):
        for c, val in enumerate(row, start=1):
            tbl.Cell(r, c).Range.Text = val
    rng2 = _end_range(doc)
    rng2.InsertParagraphAfter()


def _add_code(doc, caption: str, no: int, code: str) -> None:
    _add_text(doc, f"Листинг {no} – {caption}", center=True, indent=False)
    for line in code.strip().splitlines():
        rng = _end_range(doc)
        rng.Font.Name = "Courier New"
        rng.Font.Size = 11
        rng.ParagraphFormat.FirstLineIndent = 0
        rng.InsertAfter(line if line else " ")
        rng.InsertParagraphAfter()


def _setup_page(doc) -> None:
    for i in range(1, doc.Sections.Count + 1):
        ps = doc.Sections(i).PageSetup
        ps.TopMargin = 56.7
        ps.BottomMargin = 56.7
        ps.LeftMargin = 85.0
        ps.RightMargin = 42.5
        footer = doc.Sections(i).Footers(1)
        footer.PageNumbers.Add(1)  # wdAlignPageNumberCenter


def build_com() -> None:
    figs = _make_figures()
    word = _wd_app()
    doc = word.Documents.Add()
    _setup_page(doc)

    for line in (META["ministry"], "", META["university"], META["institute"], META["department"]):
        _add_text(doc, line, center=True, indent=False)
    _add_text(doc, META["work_type"], bold=True, center=True, size=16, indent=False)
    _add_text(doc, "на тему:", center=True, indent=False)
    _add_text(doc, f"«{META['topic']}»", bold=True, center=True, indent=False)
    _add_text(doc, META["student_label"], indent=False)
    _add_text(doc, META["student"], indent=False)
    _add_text(doc, META["supervisor_label"], indent=False)
    _add_text(doc, META["supervisor"], indent=False)
    _add_text(doc, f"{META['city']} {META['year']}", center=True, indent=False)
    _page_break(doc)

    _add_text(doc, "ЗАДАНИЕ НА ВЫПУЛНЕНИЕ ВЫПУСКНОЙ КВАЛИФИКАЦИОННОЙ РАБОТЫ", bold=True, center=True, indent=False)
    _add_text(
        doc,
        f"Тема: «{META['topic']}». Исходные данные: СИРС-5.1, методические материалы, экспорт уроков. "
        "Содержание: введение, 3 главы, заключение, приложения.",
        indent=False,
    )
    _page_break(doc)

    _add_text(doc, "РЕФЕРАТ", bold=True, center=True, size=16, indent=False)
    _add_text(
        doc,
        f"УДК {META['udk']}. Ключевые слова: {META['keywords']}. "
        "Цель — разработка программного комплекса СИРС на Python/PyQt6 для дошкольников. "
        "Результат — десктопное приложение с олимпиадой, диагностикой, самостоятельной работой и отчётами Word.",
    )
    _page_break(doc)

    _add_text(doc, "СОДЕРЖАНИЕ", bold=True, center=True, size=16, indent=False)
    rng = _end_range(doc)
    toc = doc.TablesOfContents.Add(
        Range=rng,
        UseHeadingStyles=True,
        UpperHeadingLevel=1,
        LowerHeadingLevel=3,
    )
    _add_text(doc, "Обновите оглавление в Word: правый щелчок → Обновить поле.", indent=True)
    _page_break(doc)

    _add_heading(doc, "ВВЕДЕНИЕ")
    _add_text(
        doc,
        "Актуальность развития словесно-логического мышления дошкольников и необходимость "
        "современной кроссплатформенной реализации АСО «СИРС-5.1» обоснованы в пояснительной записке. "
        "Цель — разработка Python-клона с темой Golden и полным каталогом уроков 0 уровня.",
    )

    _add_heading(doc, "1 АНАЛИТИЧЕСКАЯ ЧАСТЬ")
    _add_heading(doc, "1.1 Характеристика предметной области", 2)
    _add_text(
        doc,
        "Задания представлены матрицами изображений 2×2 и 3×3: аналогия, классификация, различие, сравнение.",
    )
    _add_heading(doc, "1.2 Обзор аналогов", 2)
    _add_table(
        doc,
        ["Средство", "Аудитория", "Платформа"],
        [
            ["СИРС-5.1", "0–11 класс", "Windows"],
            ["Разработанный комплекс", "Дошкольники", "Win/Linux"],
        ],
    )
    _add_heading(doc, "1.3 Постановка задачи", 2)
    _add_text(doc, "Реализовать GUI, уроки JSON, сессии, оценки 2–5, экспорт docx, адаптивность 800×600.")

    _add_heading(doc, "2 ПРОЕКТНАЯ ЧАСТЬ")
    _add_heading(doc, "2.1 Требования", 2)
    _add_table(doc, ["ID", "Требование"], [["Ф-01", "Вход и регистрация"], ["Ф-02", "Олимпиада"], ["Ф-03", "Диагностика"]])
    _add_heading(doc, "2.2 Архитектура", 2)
    if "fig1_architecture.png" in figs:
        _add_picture(doc, figs["fig1_architecture.png"], "Модульная архитектура", 1)
    _add_text(doc, "Слои: main.py, ui/, screens/, services/, tasks/, data/, assets/.")
    if "fig2_navigation.png" in figs:
        _add_picture(doc, figs["fig2_navigation.png"], "Навигация пользователя", 2)

    _add_heading(doc, "3 ТЕХНОЛОГИЧЕСКАЯ ЧАСТЬ")
    _add_heading(doc, "3.1 Реализация", 2)
    _add_code(doc, "main.py", 1, _read_snippet("main.py", 20))
    _add_code(doc, "main_window.py", 2, _read_snippet("ui/main_window.py", 35))
    _add_code(doc, "olympiad_loader.py", 3, _read_snippet("tasks/olympiad_loader.py", 40))
    if "fig3_grading.png" in figs:
        _add_picture(doc, figs["fig3_grading.png"], "Шкала оценок", 3)
    _add_heading(doc, "3.2 Тестирование", 2)
    _add_table(
        doc,
        ["Сценарий", "Результат"],
        [["Запуск main.py", "Пройден"], ["smoke_test", "Пройден"], ["Экспорт Word", "Пройден"]],
    )

    _add_heading(doc, "ЗАКЛЮЧЕНИЕ")
    _add_text(doc, "Цель достигнута: создан программный комплекс СИРС на Python с полным UI и данными 0 уровня.")

    _add_heading(doc, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ")
    for i, s in enumerate(
        [
            "ГОСТ 7.32-2017. Отчёт о НИР. Структура и правила оформления.",
            "ГОСТ 34.602-2020. Техническое задание на АС.",
            "Документация PyQt6 — https://doc.qt.io/qtforpython-6/",
            "Документация Python 3 — https://docs.python.org/3/",
            "Выготский Л.С. Мышление и речь. — М.: Лабиринт, 1999.",
        ],
        1,
    ):
        p = doc.Paragraphs.Add()
        p.Range.Text = f"{i}. {s}"
        p.Range.Font.Name = "Times New Roman"
        p.Range.Font.Size = 14

    try:
        toc.Update()
    except Exception:
        pass

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.SaveAs2(str(OUT_DOCX.resolve()), FileFormat=WD_FORMAT_DOCX)
    doc.SaveAs2(str(OUT_DOC.resolve()), FileFormat=WD_FORMAT_DOC)
    doc.Close(False)
    word.Quit()
    print(f"Создан: {OUT_DOCX}")
    print(f"Создан: {OUT_DOC}")


if __name__ == "__main__":
    build_com()
