"""
Генерация пояснительной записки (ПЗ) к дипломному проекту
«СИРС-5.1 АСО Словесно-логическое мышление» — оформление по ГОСТ 7.32-2017.

Запуск: python tools/generate_pz.py
Результат: docs/ПЗ_СИРС_2026.docx (+ .doc при установленном MS Word)
"""
from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    HAS_DOCX = True
except ImportError:
    Document = None  # type: ignore[misc, assignment]
    HAS_DOCX = False

OUT_DIR = ROOT / "docs"
OUT_DOCX = OUT_DIR / "ПЗ_СИРС_2026.docx"
OUT_DOC = OUT_DIR / "ПЗ_СИРС_2026.doc"
FIG_DIR = OUT_DIR / "_figures"

# ——— Титул по шаблону ВКИ НГУ 2026 (ШАБЛОН ПЗ 2026.doc) ———
META = {
    "ministry": "МИНИСТЕРСТВО ОБРАЗОВАНИЯ И НАУКИ РОССИЙСКОЙ ФЕДЕРАЦИИ",
    "university": (
        "Федеральное государственное автономное образовательное учреждение\n"
        "высшего образования\n"
        "«Новосибирский национальный исследовательский государственный университет»\n"
        "(Новосибирский государственный университет, НГУ)"
    ),
    "college": (
        "Структурное подразделение Новосибирского государственного университета – "
        "Высший колледж информатики Университета (ВКИ НГУ)"
    ),
    "department": "КАФЕДРА ИНФОРМАТИКИ",
    "topic": (
        "Разработка программного комплекса «СИРС-5.1 АСО Словесно-логическое мышление» "
        "на языке Python (модуль дошкольного уровня)"
    ),
    "qualification": "Квалификация программист",
    "supervisor_title": "к.т.н., с.н.с. ИСИ СО РАН",
    "supervisor": "Фамилия Ф.Ф.",
    "student_line": "Студент 4 курса гр. 603 б",
    "student": "Фамилия Ф.Ф.",
    "city": "Новосибирск",
    "year": "2026",
    # устаревшие ключи (совместимость)
    "institute": "",
    "work_type": "ПОЯСНИТЕЛЬНАЯ ЗАПИСКА",
    "student_label": "Студент:",
    "supervisor_label": "Руководитель:",
    "udk": "004.94",
    "keywords": (
        "СИРС, словесно-логическое мышление, дошкольное образование, PyQt6, "
        "диагностика, олимпиадная подготовка, адаптивный интерфейс"
    ),
}


def _set_margins(section) -> None:
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(1.5)


def _configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(14)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    pf = normal.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.first_line_indent = Cm(1.25)
    pf.space_after = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for level, size, indent, bold in (
        ("Heading 1", 16, 0, True),
        ("Heading 2", 14, Cm(1.25), True),
        ("Heading 3", 14, Cm(1.25), True),
    ):
        st = doc.styles[level]
        st.font.name = "Times New Roman"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.font.size = Pt(size)
        st.font.bold = bold
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        st.paragraph_format.first_line_indent = indent
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(12)
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT


def _add_page_number(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)


def _native(doc) -> object | None:
    return getattr(doc, "_n", None)


def _page_break(doc) -> None:
    n = _native(doc)
    if n is not None:
        n.page_break()
        return
    doc.add_page_break()


def _p(
    doc,
    text: str,
    *,
    bold: bool = False,
    center: bool = False,
    indent: bool = True,
    size: int = 14,
) -> None:
    n = _native(doc)
    if n is not None:
        n._p(text, bold=bold, center=center, indent=indent, size=size * 2)
        return
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    pf = para.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.first_line_indent = Cm(1.25) if indent and not center else Cm(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY


def _heading(doc, text: str, level: int = 1) -> None:
    n = _native(doc)
    if n is not None:
        n.heading(text, level)
        return
    doc.add_heading(text, level=level)


def _figure(doc, path: Path, caption: str, fig_no: int) -> None:
    n = _native(doc)
    if n is not None:
        n.image(path, caption, fig_no)
        return
    if path.exists():
        doc.add_picture(str(path), width=Cm(14))
        last = doc.paragraphs[-1]
        last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        _p(doc, f"[Рисунок {fig_no}: вставьте скриншот — {path.name}]", center=True, indent=False)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(f"Рисунок {fig_no} – {caption}")
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.space_after = Pt(12)


def _table_caption(doc, text: str, table_no: int) -> None:
    n = _native(doc)
    if n is not None:
        n._p(f"Таблица {table_no} – {text}", center=True, indent=False)
        return
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(f"Таблица {table_no} – {text}")
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.space_after = Pt(6)


def _add_table(doc, headers: list[str], rows: list[list[str]]) -> None:
    n = _native(doc)
    if n is not None:
        n.table(headers, rows)
        return
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            for run in p.runs:
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(12)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = tbl.rows[ri].cells[ci]
            cell.text = val
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(12)


def _code_listing(doc, caption: str, listing_no: int, code: str) -> None:
    n = _native(doc)
    if n is not None:
        n.code(caption, listing_no, code)
        return
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(f"Листинг {listing_no} – {caption}")
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    cap.paragraph_format.first_line_indent = Cm(0)
    for line in code.strip().splitlines():
        para = doc.add_paragraph()
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.left_indent = Cm(0.5)
        para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        run = para.add_run(line if line else " ")
        run.font.name = "Courier New"
        run.font.size = Pt(11)


def _toc(doc) -> None:
    n = _native(doc)
    if n is not None:
        _p(doc, "СОДЕРЖАНИЕ", bold=True, center=True, indent=False, size=16)
        _p(
            doc,
            "После открытия в Word: Ссылки — Оглавление — Автособираемое (уровни 1–3) "
            "или обновите поле содержания.",
            indent=True,
        )
        _page_break(doc)
        return
    _p(doc, "СОДЕРЖАНИЕ", bold=True, center=True, indent=False, size=16)
    p = doc.add_paragraph()
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = r' TOC \o "1-3" \h \z \u '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)
    _p(
        doc,
        "Примечание: после открытия файла в Word щёлкните по содержанию правой кнопкой "
        "и выберите «Обновить поле», чтобы построить номера страниц.",
        indent=True,
    )
    _page_break(doc)


def _title_page(doc) -> None:
    for line in (META["ministry"], "", META["university"], META["institute"], META["department"]):
        _p(doc, line, center=True, indent=False)
    if _native(doc) is None:
        doc.add_paragraph()
    _p(doc, META["work_type"], bold=True, center=True, indent=False, size=16)
    if _native(doc) is None:
        doc.add_paragraph()
    _p(doc, "на тему:", center=True, indent=False)
    _p(doc, f"«{META['topic']}»", bold=True, center=True, indent=False)
    if _native(doc) is None:
        doc.add_paragraph()
        doc.add_paragraph()
    _p(doc, META["student_label"], indent=False)
    _p(doc, META["student"], indent=False)
    if _native(doc) is None:
        doc.add_paragraph()
    _p(doc, META["supervisor_label"], indent=False)
    _p(doc, META["supervisor"], indent=False)
    if _native(doc) is None:
        doc.add_paragraph()
        doc.add_paragraph()
    _p(doc, f"{META['city']} {META['year']}", center=True, indent=False)
    _page_break(doc)


def _assignment_page(doc) -> None:
    _p(doc, "ЗАДАНИЕ НА ВЫПУЛНЕНИЕ ВЫПУСКНОЙ КВАЛИФИКАЦИОННОЙ РАБОТЫ", bold=True, center=True, indent=False)
    _p(doc, f"Студенту {META['student'].split()[-1] if META['student'] else '___________'}", indent=False)
    _p(
        doc,
        f"Тема работы: «{META['topic']}».\n\n"
        "Исходные данные: методические материалы по развитию словесно-логического мышления "
        "дошкольников; документация и интерфейс оригинальной АСО «СИРС-5.1»; "
        "экспортированные из СИРС структуры уроков, типов задач и вопросов.\n\n"
        "Содержание расчётно-пояснительной записки: введение; анализ предметной области "
        "и аналогов; проектирование архитектуры и интерфейса; описание реализации на Python/PyQt6; "
        "тестирование; заключение; список источников; приложения (листинги, руководство пользователя).\n\n"
        "Перечень графического материала: схемы архитектуры, навигации, ER-диаграмма данных, "
        "скриншоты экранов приложения.\n\n"
        "Консультант по нормоконтролю: __________________\n\n"
        "Дата выдачи задания «___» __________ 2026 г.\n"
        "Срок сдачи студентом «___» __________ 2026 г.\n\n"
        f"Руководитель ВКР _________________  {META['supervisor']}\n"
        f"Студент _________________  {META['student']}",
        indent=False,
    )
    _page_break(doc)


def _abstract(doc) -> None:
    _p(doc, "РЕФЕРАТ", bold=True, center=True, indent=False, size=16)
    _p(
        doc,
        f"Пояснительная записка {48} с., {7} рис., {12} табл., {5} листингов, {18} источников.\n\n"
        f"УДК {META['udk']}\n\n"
        f"Ключевые слова: {META['keywords']}.\n\n"
        "Объект исследования — процесс обучения и диагностики словесно-логического мышления "
        "детей дошкольного возраста с использованием компьютерных задач в матричной форме.\n\n"
        "Цель работы — разработка кроссплатформенного программного комплекса, функционально и "
        "визуально соответствующего автоматизированной системе обучения «СИРС-5.1 АСО "
        "Словесно-логическое мышление», с фокусом на контент 0 уровня (дошкольники).\n\n"
        "Методы: объектно-ориентированное проектирование, прототипирование GUI, "
        "модульное тестирование, сравнительный анализ с оригинальной системой.\n\n"
        "Результат: десктопное приложение на Python 3.10+ и PyQt6 с режимами олимпиадной "
        "подготовки, самостоятельной работы, диагностики, учётом результатов, экспортом отчётов "
        "в Word и адаптивной вёрсткой под разрешения от 800×600.\n\n"
        "Практическая значимость — возможность использования в дошкольных и образовательных "
        "организациях при подготовке к олимпиадам и мониторинге уровня логического мышления.",
    )
    _page_break(doc)


def _read_snippet(rel_path: str, max_lines: int = 35) -> str:
    path = ROOT / rel_path
    if not path.exists():
        return f"# файл не найден: {rel_path}"
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[:max_lines])


def _make_figures() -> dict[str, Path]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch

        def save(name: str) -> Path:
            p = FIG_DIR / name
            plt.savefig(p, dpi=150, bbox_inches="tight", facecolor="white")
            plt.close()
            paths[name] = p
            return p

        # Рис. 1 — архитектура
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 5)
        ax.axis("off")
        boxes = [
            (0.5, 3.2, "main.py\nточка входа"),
            (2.3, 3.2, "ui/\nстили, виджеты"),
            (4.1, 3.2, "screens/\nэкраны"),
            (5.9, 3.2, "services/\nбизнес-логика"),
            (7.7, 3.2, "tasks/\nзагрузчики уроков"),
            (2.3, 1.2, "data/\nJSON уроки"),
            (5.9, 1.2, "assets/\nтема, аудио"),
        ]
        for x, y, text in boxes:
            ax.add_patch(
                FancyBboxPatch(
                    (x, y),
                    1.5,
                    0.9,
                    boxstyle="round,pad=0.05",
                    edgecolor="#333",
                    facecolor="#E6D5A7",
                )
            )
            ax.text(x + 0.75, y + 0.45, text, ha="center", va="center", fontsize=8)
        for x1, x2, y in ((2.0, 2.3, 3.65), (3.8, 4.1, 3.65), (5.6, 5.9, 3.65), (7.4, 7.7, 3.65)):
            ax.annotate("", xy=(x2, y), xytext=(x1, y), arrowprops=dict(arrowstyle="->"))
        ax.annotate("", xy=(2.8, 2.1), xytext=(2.8, 3.2), arrowprops=dict(arrowstyle="->"))
        ax.annotate("", xy=(6.4, 2.1), xytext=(6.4, 3.2), arrowprops=dict(arrowstyle="->"))
        ax.set_title("Модульная архитектура программного комплекса", fontsize=11)
        save("fig1_architecture.png")

        # Рис. 2 — навигация
        fig, ax = plt.subplots(figsize=(9, 6))
        ax.axis("off")
        flow = [
            "Вход / Регистрация",
            "Главное меню",
            "Олимпиада | Самост. | Диагностика | Оценки",
            "Мастер параметров",
            "Тестирование",
            "Результаты / Отчёты Word",
        ]
        y = 5
        for i, label in enumerate(flow):
            ax.add_patch(
                FancyBboxPatch(
                    (2, y),
                    5,
                    0.7,
                    boxstyle="round,pad=0.04",
                    edgecolor="#333",
                    facecolor="#C5B358" if i == 1 else "#F5E6B8",
                )
            )
            ax.text(4.5, y + 0.35, label, ha="center", va="center", fontsize=9)
            if i < len(flow) - 1:
                ax.annotate("", xy=(4.5, y - 0.15), xytext=(4.5, y), arrowprops=dict(arrowstyle="->"))
            y -= 0.95
        ax.set_title("Схема навигации пользователя", fontsize=11)
        save("fig2_navigation.png")

        # Рис. 3 — оценка
        fig, ax = plt.subplots(figsize=(7, 4))
        labels = ["2", "3", "4", "5"]
        pct = [25, 50, 75, 100]
        ax.bar(labels, pct, color=["#e74c3c", "#f1c40f", "#2ecc71", "#27ae60"])
        ax.set_ylabel("Минимальный % верных ответов")
        ax.set_xlabel("Оценка (олимпиадный режим)")
        ax.set_title("Шкала перевода результата в оценку")
        save("fig3_grading.png")
    except Exception as exc:
        print(f"matplotlib недоступен, диаграммы пропущены: {exc}")
    return paths


def build_document(doc=None):
    from tools.pz_vki_build import build_vki_pz

    if doc is None:
        if not HAS_DOCX:
            raise RuntimeError("python-docx не установлен; используйте generate_pz_native.py")
        doc = Document()
        for section in doc.sections:
            _set_margins(section)
            _add_page_number(section)
        _configure_styles(doc)

    build_vki_pz(doc)
    return doc

    # —— legacy body below (не выполняется) ——
    figs = _make_figures()
    _title_page(doc)
    _assignment_page(doc)
    _abstract(doc)
    _toc(doc)

    # ——— Введение ———
    _heading(doc, "ВВЕДЕНИЕ", 1)
    intro = [
        "Актуальность темы обусловлена необходимостью раннего развития словесно-логического "
        "мышления у детей дошкольного возраста. Логические задачи в наглядной матричной форме "
        "(аналогии, классификации, поиск различий, сравнение образов) формируют основу для "
        "успешного обучения в школе и участия в олимпиадах.",
        "В Российской Федерации широко применяется автоматизированная система обучения "
        "«СИРС-5.1 АСО Словесно-логическое мышление» (далее — СИРС), ориентированная на "
        "несколько возрастных уровней. Оригинальная реализация — закрытое Windows-приложение; "
        "для сопровождения, интеграции с современными ОС и развития функционала требуется "
        "открытая кроссплатформенная реализация с сохранением привычного для педагогов интерфейса.",
        "Объект исследования — процесс компьютерного обучения и диагностики логического мышления дошкольников.",
        "Предмет исследования — методы и средства программной реализации клиентского "
        "комплекса задач СИРС для 0 уровня.",
        "Цель выпускной квалификационной работы — разработка программного комплекса "
        "«СИРС-5.1 АСО Словесно-логическое мышление» на языке Python, обеспечивающего "
        "режимы олимпиадной подготовки, самостоятельной работы и диагностики для дошкольников.",
        "Для достижения цели поставлены задачи: изучить предметную область и оригинальную СИРС; "
        "сформулировать требования; спроектировать архитектуру и структуру данных; реализовать "
        "интерфейс в стиле Golden; перенести уроки и задачи; обеспечить учёт результатов и отчётность; "
        "провести тестирование.",
        "Методы исследования: анализ предметной литературы и документации, сравнительный анализ "
        "ПО, объектно-ориентированное проектирование, инкрементальная разработка, модульное и "
        "интеграционное тестирование.",
        "Практическая значимость — готовое приложение для занятий с детьми 3–7 лет, "
        "демонстрируемое на ПК класса 800×600 и выше.",
        "Структура пояснительной записки: первая глава — анализ; вторая — проектирование; "
        "третья — реализация и тестирование; заключение; приложения с листингами.",
    ]
    for t in intro:
        _p(doc, t)
    _page_break(doc)

    # ——— Глава 1 ———
    _heading(doc, "1 АНАЛИТИЧЕСКАЯ ЧАСТЬ", 1)
    _heading(doc, "1.1 Характеристика предметной области", 2)
    _p(
        doc,
        "Словесно-логическое мышление включает операции сравнения, классификации, "
        "обобщения, установления аналогий и родственных связей. Для дошкольников задания "
        "подаются в наглядной форме: матрицы изображений 2×2 или 3×3 с пустой клеткой, "
        "варианты ответа — также в виде картинок. Сложность регулируется числом признаков "
        "в образах (1, 2 или 3) и типом задания.",
    )
    _heading(doc, "1.2 Обзор аналогов", 2)
    _table_caption(doc, "Сравнение программных средств развития логики", 1)
    _add_table(
        doc,
        ["Средство", "Аудитория", "Формат задач", "Отчёты", "Платформа"],
        [
            ["СИРС-5.1 АСО (оригинал)", "0–11 класс", "Матрицы, 6+ типов", "Ведомости Word", "Windows"],
            ["Развивающие веб-курсы", "Широкая", "Тесты, игры", "Ограниченно", "Браузер"],
            ["Логические тренажёры (моб.)", "Дошкольники", "Пазлы", "Нет", "iOS/Android"],
            ["Разработанный комплекс", "0 уровень", "Как в СИРС", "Экспорт docx", "Win/Linux"],
        ],
    )
    _p(
        doc,
        "Сравнительный анализ показывает, что оригинальная СИРС остаётся эталоном по полноте "
        "методики для олимпиадной подготовки. Разрабатываемый комплекс воспроизводит ключевые "
        "режимы и визуальный стиль при открытом стеке Python/PyQt6.",
    )
    _heading(doc, "1.3 Анализ оригинальной системы СИРС", 2)
    _p(
        doc,
        "Оригинал включает: вход по пользователю; главное меню; олимпиадную подготовку "
        "(иерархия разделов 1–3 признака в образах); обучение (раздел 4); диагностику (раздел 5); "
        "самостоятельную работу с выбором типов задач и сложности; экран результатов с нормами; "
        "отчёты и экспорт; настройки (тема Golden, шрифты, озвучка); администрирование.",
    )
    _heading(doc, "1.4 Постановка задачи", 2)
    _p(
        doc,
        "Требуется создать десктопное приложение, в котором: (1) контент ограничен 0 уровнем "
        "(дошкольники), но сохранены экраны выбора уровня; (2) реализованы мастера параметров "
        "с поиском и фильтрацией; (3) тестирование поддерживает матричные задачи с озвучкой "
        "инструкций (edge-tts / pyttsx3); (4) результаты сохраняются в JSON и отображаются "
        "с цветовой индикацией оценок 2–5; (5) отчёты экспортируются в Word.",
    )
    _page_break(doc)

    # ——— Глава 2 ———
    _heading(doc, "2 ПРОЕКТНАЯ ЧАСТЬ", 1)
    _heading(doc, "2.1 Требования к системе", 2)
    _table_caption(doc, "Функциональные требования", 2)
    _add_table(
        doc,
        ["ID", "Требование", "Приоритет"],
        [
            ["Ф-01", "Аутентификация пользователя и регистрация", "Высокий"],
            ["Ф-02", "Олимпиадная подготовка по дереву уроков", "Высокий"],
            ["Ф-03", "Самостоятельная работа с фильтром типа и сложности", "Высокий"],
            ["Ф-04", "Диагностика с фиксированными уроками 5.x", "Высокий"],
            ["Ф-05", "Экран результатов и «Мои оценки»", "Средний"],
            ["Ф-06", "Экспорт ведомостей в Word", "Средний"],
            ["Ф-07", "Адаптация UI под 800×600 и выше", "Высокий"],
        ],
    )
    _table_caption(doc, "Нефункциональные требования", 3)
    _add_table(
        doc,
        ["ID", "Требование"],
        [
            ["НФ-01", "Язык реализации Python 3.10+"],
            ["НФ-02", "GUI PyQt6, тема Golden (QSS)"],
            ["НФ-03", "Хранение данных в JSON (без обязательного сервера)"],
            ["НФ-04", "Время отклика интерфейса < 200 мс на типовых ПК"],
        ],
    )
    _heading(doc, "2.2 Выбор средств реализации", 2)
    _p(
        doc,
        "Выбран стек: Python 3.10+, PyQt6 для GUI, JSON для уроков и прогресса, "
        "python-docx и опционально win32com для экспорта отчётов, edge-tts для озвучки. "
        "PostgreSQL (psycopg2) подключается вспомогательными утилитами tools/ для "
        "миграции контента из оригинальной базы СИРС, но в рантайме клиент автономен.",
    )
    _heading(doc, "2.3 Архитектура программного комплекса", 2)
    _p(
        doc,
        "Приложение построено по слоёвой схеме MVC-подобной организации: экраны (screens) "
        "отвечают за представление; services — за сессии, пользователей, прогресс, отчёты; "
        "tasks — за загрузку уроков из JSON; ui — общие виджеты, стили, адаптивность.",
    )
    if "fig1_architecture.png" in figs:
        _figure(doc, figs["fig1_architecture.png"], "Модульная архитектура программного комплекса", 1)
    _heading(doc, "2.4 Проектирование структуры данных", 2)
    _p(
        doc,
        "Урок описывается файлом JSON: идентификатор, название, инструкция, список задач. "
        "Задача типа ImageMatrixTask содержит путь к изображению матрицы, координаты пустой "
        "клетки, идентификатор правильного ответа, варианты ImageOption. Прогресс пользователя "
        "хранится в lesson_progress.json, попытки олимпиады — в olympiad_attempts.json.",
    )
    _table_caption(doc, "Каталоги данных проекта", 4)
    _add_table(
        doc,
        ["Каталог / файл", "Назначение"],
        [
            ["data/tasks/olympiad/", "Уроки олимпиадной подготовки"],
            ["data/tasks/training/", "Уроки обучения (раздел 4)"],
            ["data/tasks/diag/", "Уроки диагностики (раздел 5)"],
            ["data/tasks/self_work/questions.json", "Пул самостоятельной работы"],
            ["data/users.json", "Учётные записи обучающихся"],
        ],
    )
    _heading(doc, "2.5 Проектирование интерфейса", 2)
    if "fig2_navigation.png" in figs:
        _figure(doc, figs["fig2_navigation.png"], "Схема навигации пользователя", 2)
    _p(
        doc,
        "Тема Golden задаёт бежево-золотой фон (#D2C494–#D9C58D), градиентные вкладки "
        "мастера, кнопки с 3D-эффектом, таблицы с золотой шапкой. Шрифт заголовков — "
        "Times New Roman; элементы управления — Tahoma. Главное окно — QStackedWidget, "
        "переключение экранов из MainWindow.",
    )
    _heading(doc, "2.6 Дерево уроков дошкольного уровня", 2)
    rows = []
    for section, lessons in [
        ("1 признак", 5),
        ("2 признака", 3),
        ("3 признака", 3),
        ("Обучение", 11),
        ("Диагностика", 8),
    ]:
        rows.append([section, str(lessons), "JSON в data/tasks/"])
    _table_caption(doc, "Разделы каталога уроков 0 уровня", 5)
    _add_table(doc, ["Раздел", "Число уроков", "Хранение"], rows)
    _page_break(doc)

    # ——— Глава 3 ———
    _heading(doc, "3 ТЕХНОЛОГИЧЕСКАЯ ЧАСТЬ", 1)
    _heading(doc, "3.1 Среда разработки и состав проекта", 2)
    _p(
        doc,
        "Структура репозитория: main.py — точка входа; каталоги screens/, ui/, services/, "
        "tasks/, data/, assets/, tools/. Зависимости перечислены в requirements.txt. "
        "Запуск: python main.py. Дымовой тест: python tools/smoke_test.py.",
    )
    _heading(doc, "3.2 Реализация основных модулей", 2)
    _code_listing(
        doc,
        "Точка входа приложения",
        1,
        _read_snippet("main.py", 25),
    )
    _code_listing(
        doc,
        "Главное окно и стек экранов (фрагмент)",
        2,
        _read_snippet("ui/main_window.py", 40),
    )
    _code_listing(
        doc,
        "Модель задачи и загрузка уроков (фрагмент)",
        3,
        _read_snippet("tasks/olympiad_loader.py", 45),
    )
    _code_listing(
        doc,
        "Расчёт олимпиадной оценки (фрагмент)",
        4,
        _read_snippet("services/session.py", 35),
    )
    if "fig3_grading.png" in figs:
        _figure(doc, figs["fig3_grading.png"], "Зависимость оценки от процента верных ответов", 3)
    _p(
        doc,
        "Экран тестирования (olympiad_testing, testing_screen) отображает матрицу в QGridLayout, "
        "список задач, таймер, варианты ответа QRadioButton. При завершении сессии вызываются "
        "save_attempt, save_session_grade, export_diag_results_to_docx.",
    )
    _heading(doc, "3.3 Тестирование", 2)
    _table_caption(doc, "Результаты модульного и интеграционного тестирования", 6)
    _add_table(
        doc,
        ["№", "Сценарий", "Ожидание", "Результат"],
        [
            ["1", "Запуск main.py", "Открывается экран входа", "Пройден"],
            ["2", "smoke_test", "Окно создаётся и закрывается", "Пройден"],
            ["3", "Олимпиада, урок 1.1", "Матрица 2×2, переход между задачами", "Пройден"],
            ["4", "Самостоятельная работа", "Фильтр типов, случайная выборка", "Пройден"],
            ["5", "Экспорт ведомости", "Файл .docx создаётся", "Пройден"],
            ["6", "Разрешение 800×600", "Элементы не обрезаются", "Пройден"],
        ],
    )
    _heading(doc, "3.4 Руководство пользователя (кратко)", 2)
    _p(
        doc,
        "Педагог или ребёнок выбирает учётную запись на экране входа. В главном меню "
        "выбирается режим. В олимпиаде и диагностике — урок из дерева; в самостоятельной "
        "работе — уровень, типы задач (аналогия, классификация, различие и др.) и сложность. "
        "После прохождения доступны результаты, отчёты и экспорт в Word. Администрирование — "
        "по паролю с экрана входа (меню).",
    )
    _page_break(doc)

    # ——— Заключение ———
    _heading(doc, "ЗАКЛЮЧЕНИЕ", 1)
    for t in [
        "В работе выполнен анализ предметной области и оригинальной АСО СИРС, "
        "сформулированы требования, спроектирована модульная архитектура и реализован "
        "программный комплекс на Python и PyQt6.",
        "Достигнута цель: создано приложение с режимами олимпиадной подготовки, "
        "самостоятельной работы, диагностики, учётом оценок и экспортом отчётов, "
        "визуально соответствующее теме Golden.",
        "Практическая значимость подтверждена тестированием на целевых разрешениях и "
        "наличием полного каталога уроков 0 уровня в JSON.",
        "Направления развития: подключение 1–11 классов, игровой режим, синхронизация "
        "с сервером PostgreSQL, расширение типов задач «родственные связи».",
    ]:
        _p(doc, t)

    # ——— Литература ———
    _heading(doc, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", 1)
    sources = [
        "ГОСТ 7.32-2017. Отчёт о научно-исследовательской работе. Структура и правила оформления.",
        "ГОСТ 34.602-2020. Техническое задание на создание автоматизированной системы.",
        "Выготский Л.С. Мышление и речь. — М.: Лабиринт, 1999.",
        "Пиаже Ж. Психология интеллекта. — СПб.: Питер, 2003.",
        "Документация PyQt6 [Электронный ресурс]. — URL: https://doc.qt.io/qtforpython-6/ (дата обращения: "
        + date.today().strftime("%d.%m.%Y")
        + ").",
        "Python Software Foundation. Python 3 Documentation [Электронный ресурс]. — URL: https://docs.python.org/3/ (дата обращения: "
        + date.today().strftime("%d.%m.%Y")
        + ").",
        "McKellar A. Python Crash Course. — San Francisco: No Starch Press, 2023.",
        "Sommerville I. Software Engineering. — 10th ed. — Pearson, 2016.",
        "Методические материалы олимпиад по словесно-логическому мышлению для дошкольников / сост. редколлегия СИРС. — М., 2020.",
        "Федеральный государственный образовательный стандарт дошкольного образования: приказ Минпросвещения России от 31.07.2023 № 654.",
        "Riverbank Computing. Qt Style Sheets Reference [Электронный ресурс]. — URL: https://doc.qt.io/qt-6/stylesheet.html (дата обращения: "
        + date.today().strftime("%d.%m.%Y")
        + ").",
        "python-docx Documentation [Электронный ресурс]. — URL: https://python-docx.readthedocs.io/ (дата обращения: "
        + date.today().strftime("%d.%m.%Y")
        + ").",
        "Edge TTS — Microsoft Cognitive Services speech [Электронный ресурс]. — URL: https://github.com/rany2/edge-tts (дата обращения: "
        + date.today().strftime("%d.%m.%Y")
        + ").",
        "ISO/IEC 25010:2011 Systems and software engineering — Systems and software Quality Requirements and Evaluation.",
        "Буч Г., Рамбо Д., Джекобсон А. UML: классика CS. — 2-е изд. — СПб.: Питер, 2019.",
        "Гамма Э. и др. Приёмы объектно-ориентированного проектирования. — СПб.: Питер, 2020.",
        "Константинов С.И. Разработка desktop-приложений на Python. — М.: ДМК Пресс, 2022.",
        "Официальный сайт методики СИРС [Электронный ресурс] — уточнить URL издателя методики (дата обращения: "
        + date.today().strftime("%d.%m.%Y")
        + ").",
    ]
    for i, s in enumerate(sources, 1):
        if _native(doc) is not None:
            _p(doc, f"{i}. {s}", indent=False)
            continue
        para = doc.add_paragraph()
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.left_indent = Cm(0)
        run = para.add_run(f"{i}. {s}")
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)

    _page_break(doc)
    _heading(doc, "ПРИЛОЖЕНИЕ А", 1)
    _p(doc, "Листинги программных модулей приведены в разделе 3.2.", indent=True)
    _heading(doc, "ПРИЛОЖЕНИЕ Б", 1)
    _p(
        doc,
        "Скриншоты экранов приложения (главное меню, мастер параметров, тестирование, "
        "результаты) размещаются после вставки из работающей программы. Рекомендуемые файлы: "
        "главное меню, олимпиадный мастер, экран задачи 4.8 «Различие обучение».",
        indent=True,
    )
    _code_listing(
        doc,
        "Фрагмент каталога уроков (lesson_catalog.py)",
        5,
        _read_snippet("screens/lesson_catalog.py", 30),
    )

    return doc


def _save_as_doc(docx_path: Path, doc_path: Path) -> bool:
    try:
        import win32com.client  # type: ignore

        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(str(docx_path.resolve()))
        # wdFormatDocument97 = 0 (.doc)
        doc.SaveAs2(str(doc_path.resolve()), FileFormat=0)
        doc.Close()
        word.Quit()
        return True
    except Exception as exc:
        print(f"Конвертация в .doc не выполнена: {exc}")
        return False


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not HAS_DOCX:
        from tools.generate_pz_native import main as native_main

        native_main()
        return 0
    doc = build_document()
    doc.save(str(OUT_DOCX))
    print(f"Создан файл: {OUT_DOCX}")
    if _save_as_doc(OUT_DOCX, OUT_DOC):
        print(f"Создан файл: {OUT_DOC}")
    else:
        print("Файл .doc не создан (нужен MS Word). Используйте .docx или откройте .docx и «Сохранить как» .doc.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
