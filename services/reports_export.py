from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import QFileDialog, QMessageBox, QWidget, QTableWidget
from services.olympiad_history import load_attempts
from services.lesson_progress import get_user_grades

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt
except Exception:  # pragma: no cover - optional dependency
    Document = None  # type: ignore[assignment]

try:  # pragma: no cover - optional dependency (Windows COM)
    import win32com.client  # type: ignore
except Exception:  # pragma: no cover
    win32com = None  # type: ignore[assignment]


def _ensure_docx_available(parent: QWidget | None) -> bool:
    if Document is not None:
        return True
    QMessageBox.warning(
        parent,
        "Экспорт в Word",
        (
            "Библиотека python-docx не установлена.\n\n"
            "Установите её командой:\n"
            "pip install python-docx"
        ),
    )
    return False


def _word_com_available() -> bool:
    return "win32com" in globals() and win32com is not None  # type: ignore[truthy-function]


def _friendly_word_com_error(exc: Exception) -> str:
    # Частая причина: Word не установлен → “Class not registered”.
    msg = str(exc)
    if "-2147221005" in msg or "класс" in msg.lower():
        return (
            "Microsoft Word не установлен (или не зарегистрирован как COM-компонент).\n\n"
            "Варианты решения:\n"
            "1) Установить Microsoft Word, либо\n"
            "2) Установить python-docx: pip install python-docx (Word тогда не нужен)."
        )
    return f"Ошибка экспорта: {exc}"


def _export_table_with_word_com(word_doc, table: QTableWidget, *, include_check_column: bool) -> None:
    # Данные из таблицы.
    headers: list[str] = []
    cols = table.columnCount()
    rows = table.rowCount()
    if rows <= 0 or cols <= 0:
        return

    for c in range(cols):
        item = table.horizontalHeaderItem(c)
        headers.append(item.text() if item is not None else "")

    data: list[list[str]] = []
    for r in range(rows):
        row_vals: list[str] = []
        for c in range(cols):
            item = table.item(r, c)
            row_vals.append(item.text() if item is not None else "")
        data.append(row_vals)

    first_col_offset = 0
    if include_check_column and headers and (headers[0] == "" or headers[0] == " "):
        first_col_offset = 1

    visible_headers = headers[first_col_offset:]
    visible_data = [row[first_col_offset:] for row in data]

    num_rows = 1 + len(visible_data)
    num_cols = len(visible_headers)

    # В COM Word позиции Range иногда дают отрицательные значения,
    # если документ пустой — поэтому защищаемся.
    end_pos = int(word_doc.Content.End)
    start_pos = max(end_pos - 1, 0)
    rng = word_doc.Range(start_pos, start_pos)
    tbl = word_doc.Tables.Add(rng, num_rows, num_cols)

    # Шапка.
    for c, text in enumerate(visible_headers, start=1):
        cell = tbl.Cell(1, c)
        cell.Range.Text = "" if text is None else str(text)

    # Строки.
    for r, row_vals in enumerate(visible_data, start=2):
        for c, text in enumerate(row_vals, start=1):
            cell = tbl.Cell(r, c)
            cell.Range.Text = "" if text is None else str(text)


def _export_diag_results_to_docx_com(parent: QWidget, table: QTableWidget, info_text: str) -> None:
    if not _word_com_available():
        QMessageBox.warning(
            parent,
            "Экспорт в Word",
            "Не удалось найти COM-библиотеку Word (win32com).\n\n"
            "Поставьте python-docx или убедитесь, что на ПК установлен Microsoft Word.",
        )
        return

    path = _choose_docx_path(parent, "Ведомость_диагностика.docx")
    if not path:
        return

    try:
        word = win32com.client.Dispatch("Word.Application")  # type: ignore[name-defined]
        word.Visible = False
        doc = word.Documents.Add()

        # Заголовок и строки информации.
        p = doc.Paragraphs.Add()
        p.Range.Text = "Ведомость по диагностике"
        p.Range.Font.Bold = True
        p.Range.Font.Size = 14
        p.Range.ParagraphFormat.Alignment = 1  # center
        doc.Paragraphs.Add().Range.Text = ""

        for line in info_text.splitlines():
            if not line.strip():
                continue
            pr = doc.Paragraphs.Add()
            pr.Range.Text = line
            pr.Range.ParagraphFormat.Alignment = 0  # left

        doc.Paragraphs.Add().Range.Text = ""
        _export_table_with_word_com(doc, table, include_check_column=True)

        doc.SaveAs(str(path))
        doc.Close()
        word.Quit()
    except Exception as e:  # pragma: no cover
        QMessageBox.warning(parent, "Экспорт в Word", _friendly_word_com_error(e))
        return

    QMessageBox.information(
        parent,
        "Экспорт в Word",
        f"Ведомость сохранена в файл:\n{path}",
    )


def _export_olympiad_results_to_docx_com(
    parent: QWidget,
    main_table: QTableWidget,
    detail_table: QTableWidget,
    info_text: str,
) -> None:
    if not _word_com_available():
        QMessageBox.warning(
            parent,
            "Экспорт в Word",
            "Не удалось найти COM-библиотеку Word (win32com).\n\n"
            "Поставьте python-docx или убедитесь, что на ПК установлен Microsoft Word.",
        )
        return

    path = _choose_docx_path(parent, "Ведомость_олимпиада.docx")
    if not path:
        return

    try:
        word = win32com.client.Dispatch("Word.Application")  # type: ignore[name-defined]
        word.Visible = False
        doc = word.Documents.Add()

        p = doc.Paragraphs.Add()
        p.Range.Text = "Ведомость по олимпиадной подготовке"
        p.Range.Font.Bold = True
        p.Range.Font.Size = 14
        p.Range.ParagraphFormat.Alignment = 1
        doc.Paragraphs.Add().Range.Text = ""

        for line in info_text.splitlines():
            if not line.strip():
                continue
            pr = doc.Paragraphs.Add()
            pr.Range.Text = line
            pr.Range.ParagraphFormat.Alignment = 0

        doc.Paragraphs.Add().Range.Text = ""
        pr = doc.Paragraphs.Add()
        pr.Range.Text = "Основные показатели:"
        pr.Range.Font.Bold = True
        doc.Paragraphs.Add().Range.Text = ""
        _export_table_with_word_com(doc, main_table, include_check_column=False)

        doc.Paragraphs.Add().Range.Text = ""
        pr2 = doc.Paragraphs.Add()
        pr2.Range.Text = "Ответы по задачам:"
        pr2.Range.Font.Bold = True
        doc.Paragraphs.Add().Range.Text = ""
        _export_table_with_word_com(doc, detail_table, include_check_column=False)

        doc.SaveAs(str(path))
        doc.Close()
        word.Quit()
    except Exception as e:  # pragma: no cover
        QMessageBox.warning(parent, "Экспорт в Word", _friendly_word_com_error(e))
        return

    QMessageBox.information(
        parent,
        "Экспорт в Word",
        f"Ведомость сохранена в файл:\n{path}",
    )


def _default_save_path(default_name: str) -> str:
    home = Path.home()
    return str(home / default_name)


def _choose_docx_path(parent: QWidget | None, default_name: str) -> str | None:
    start_path = _default_save_path(default_name)
    file_name, _ = QFileDialog.getSaveFileName(
        parent,
        "Сохранить ведомость в Word",
        start_path,
        "Документы Word (*.docx)",
    )
    if not file_name:
        return None
    if not file_name.lower().endswith(".docx"):
        file_name += ".docx"
    return file_name


def _fill_header(document, title: str, info_lines: list[str]) -> None:
    # Заголовок.
    hdr = document.add_paragraph()
    run = hdr.add_run(title)
    run.bold = True
    hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hdr.style.font.size = Pt(14)

    document.add_paragraph()

    for line in info_lines:
        if not line.strip():
            continue
        p = document.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    document.add_paragraph()


def _export_table(document, table: QTableWidget, include_check_column: bool = True) -> None:
    rows = table.rowCount()
    cols = table.columnCount()
    if rows <= 0 or cols <= 0:
        return

    # Данные из таблицы.
    headers: list[str] = []
    for c in range(cols):
        item = table.horizontalHeaderItem(c)
        headers.append(item.text() if item is not None else "")

    data: list[list[str]] = []
    for r in range(rows):
        row_vals: list[str] = []
        for c in range(cols):
            item = table.item(r, c)
            row_vals.append(item.text() if item is not None else "")
        data.append(row_vals)

    # При необходимости убрать вспомогательную колонку с галочками/флажками.
    first_col_offset = 0
    if include_check_column and headers and (headers[0] == "" or headers[0] == " "):
        first_col_offset = 1

    visible_headers = headers[first_col_offset:]
    visible_data = [row[first_col_offset:] for row in data]

    doc_table = document.add_table(
        rows=1 + len(visible_data),
        cols=len(visible_headers),
    )
    doc_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    doc_table.style = "Table Grid"

    # Шапка.
    for c, text in enumerate(visible_headers):
        cell = doc_table.cell(0, c)
        cell.text = text
        for p in cell.paragraphs:
            for run in p.runs:
                run.bold = True

    # Строки.
    for r, row_vals in enumerate(visible_data, start=1):
        for c, text in enumerate(row_vals):
            doc_table.cell(r, c).text = text

    # Немного сжать ширину столбцов.
    widths_cm = [Cm(1.0), Cm(5.0), Cm(3.0), Cm(3.0), Cm(2.5), Cm(3.5), Cm(1.5)]
    for col, width in enumerate(widths_cm[: doc_table.columns.__len__()]):
        for cell in doc_table.columns[col].cells:
            cell.width = width


def export_diag_results_to_docx(parent: QWidget, table: QTableWidget, info_text: str) -> None:
    """Экспорт таблицы «Результаты по Диагностике» в Word."""
    if Document is None:
        _export_diag_results_to_docx_com(parent, table, info_text)
        return
    if not _ensure_docx_available(parent):
        return

    path = _choose_docx_path(parent, "Ведомость_диагностика.docx")
    if not path:
        return

    document = Document()
    info_lines = info_text.splitlines()
    _fill_header(document, "Ведомость по диагностике", info_lines)
    _export_table(document, table, include_check_column=True)

    document.core_properties.title = "Ведомость по диагностике"
    document.core_properties.subject = "СИРС-5.1 АСО Словесно-логическое мышление"

    os.makedirs(os.path.dirname(path), exist_ok=True)
    document.save(path)

    QMessageBox.information(
        parent,
        "Экспорт в Word",
        f"Ведомость сохранена в файл:\n{path}",
    )


def export_olympiad_results_to_docx(
    parent: QWidget,
    main_table: QTableWidget,
    detail_table: QTableWidget,
    info_text: str,
) -> None:
    """Экспорт результатов по Олимпиадной подготовке в Word."""
    if Document is None:
        _export_olympiad_results_to_docx_com(
            parent, main_table, detail_table, info_text
        )
        return
    if not _ensure_docx_available(parent):
        return

    path = _choose_docx_path(parent, "Ведомость_олимпиада.docx")
    if not path:
        return

    document = Document()
    info_lines = info_text.splitlines()
    _fill_header(document, "Ведомость по олимпиадной подготовке", info_lines)

    # Сводный блок.
    document.add_paragraph("Основные показатели:")
    _export_table(document, main_table, include_check_column=False)

    document.add_paragraph()
    document.add_paragraph("Ответы по задачам:")
    _export_table(document, detail_table, include_check_column=False)

    document.core_properties.title = "Ведомость по олимпиадной подготовке"
    document.core_properties.subject = "СИРС-5.1 АСО Словесно-логическое мышление"

    os.makedirs(os.path.dirname(path), exist_ok=True)
    document.save(path)

    QMessageBox.information(
        parent,
        "Экспорт в Word",
        f"Ведомость сохранена в файл:\n{path}",
    )


def export_admin_groups_to_docx(
    parent: QWidget,
    summary_table: QTableWidget,
    students_table: QTableWidget,
    groups_text: str,
) -> None:
    """Экспорт сравнения групп из администрирования в Word."""
    if Document is None:
        _export_admin_groups_to_docx_com(
            parent, summary_table, students_table, groups_text
        )
        return
    if not _ensure_docx_available(parent):
        return

    path = _choose_docx_path(parent, "Сравнение_групп.docx")
    if not path:
        return

    document = Document()
    info_lines = [
        "Сравнение статистики групп",
        f"Группы: {groups_text or '—'}",
        f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
    ]
    _fill_header(document, "Администрирование — сравнение групп", info_lines)

    document.add_paragraph("Сводка по группам:")
    _export_table(document, summary_table, include_check_column=False)

    document.add_paragraph()
    document.add_paragraph("Ученики выбранных групп:")
    _export_table(document, students_table, include_check_column=False)

    document.core_properties.title = "Сравнение групп"
    document.core_properties.subject = "СИРС-5.1 АСО Словесно-логическое мышление"

    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    document.save(path)

    QMessageBox.information(
        parent,
        "Экспорт в Word",
        f"Отчёт сохранён в файл:\n{path}",
    )


def _export_admin_groups_to_docx_com(
    parent: QWidget,
    summary_table: QTableWidget,
    students_table: QTableWidget,
    groups_text: str,
) -> None:
    if not _word_com_available():
        QMessageBox.warning(
            parent,
            "Экспорт в Word",
            "Не удалось найти COM-библиотеку Word (win32com).\n\n"
            "Поставьте python-docx: pip install python-docx",
        )
        return

    path = _choose_docx_path(parent, "Сравнение_групп.docx")
    if not path:
        return

    try:
        word = win32com.client.Dispatch("Word.Application")  # type: ignore[name-defined]
        word.Visible = False
        doc = word.Documents.Add()

        p = doc.Paragraphs.Add()
        p.Range.Text = "Администрирование — сравнение групп"
        p.Range.Font.Bold = True
        p.Range.Font.Size = 14
        p.Range.ParagraphFormat.Alignment = 1
        doc.Paragraphs.Add().Range.Text = ""

        for line in (
            f"Группы: {groups_text or '—'}",
            f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
        ):
            pr = doc.Paragraphs.Add()
            pr.Range.Text = line
            pr.Range.ParagraphFormat.Alignment = 0

        doc.Paragraphs.Add().Range.Text = ""
        pr = doc.Paragraphs.Add()
        pr.Range.Text = "Сводка по группам:"
        pr.Range.Font.Bold = True
        doc.Paragraphs.Add().Range.Text = ""
        _export_table_with_word_com(doc, summary_table, include_check_column=False)

        doc.Paragraphs.Add().Range.Text = ""
        pr2 = doc.Paragraphs.Add()
        pr2.Range.Text = "Ученики выбранных групп:"
        pr2.Range.Font.Bold = True
        doc.Paragraphs.Add().Range.Text = ""
        _export_table_with_word_com(doc, students_table, include_check_column=False)

        doc.SaveAs(str(path))
        doc.Close()
        word.Quit()
    except Exception as e:  # pragma: no cover
        QMessageBox.warning(parent, "Экспорт в Word", _friendly_word_com_error(e))
        return

    QMessageBox.information(
        parent,
        "Экспорт в Word",
        f"Отчёт сохранён в файл:\n{path}",
    )


def _escape_xml(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _build_simple_document_xml(
    title: str,
    info_lines: list[str],
    headers: list[str],
    rows: list[list[str]],
) -> str:
    body: list[str] = [
        "<w:body>",
        f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
        f'<w:r><w:rPr><w:b/><w:sz w:val="28"/></w:rPr>'
        f"<w:t>{_escape_xml(title)}</w:t></w:r></w:p>",
    ]
    for line in info_lines:
        if not line.strip():
            continue
        body.append(
            f'<w:p><w:r><w:t>{_escape_xml(line)}</w:t></w:r></w:p>'
        )
    if headers:
        cols = len(headers)
        body.append(
            '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr>'
        )
        body.append("<w:tr>")
        for header in headers:
            body.append(
                f'<w:tc><w:p><w:r><w:rPr><w:b/></w:rPr>'
                f"<w:t>{_escape_xml(header)}</w:t></w:r></w:p></w:tc>"
            )
        body.append("</w:tr>")
        for row_vals in rows:
            body.append("<w:tr>")
            for c in range(cols):
                val = row_vals[c] if c < len(row_vals) else ""
                body.append(
                    f'<w:tc><w:p><w:r><w:t>{_escape_xml(val)}</w:t></w:r></w:p></w:tc>'
                )
            body.append("</w:tr>")
        body.append("</w:tbl>")
    body.append("</w:body>")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        + "".join(body)
        + "</w:document>"
    )


def _save_report_docx_zipfile(path: str, document_xml: str) -> None:
    import zipfile

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
    doc_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>"""

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/document.xml", document_xml.encode("utf-8"))


def _export_rows_table(document, headers: list[str], rows: list[list[str]]) -> None:
    if not headers:
        return
    doc_table = document.add_table(rows=1 + len(rows), cols=len(headers))
    doc_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    doc_table.style = "Table Grid"
    for c, text in enumerate(headers):
        cell = doc_table.cell(0, c)
        cell.text = text
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
    for r, row_vals in enumerate(rows, start=1):
        for c, text in enumerate(row_vals):
            doc_table.cell(r, c).text = "" if text is None else str(text)


def _save_report_docx(
    parent: QWidget,
    *,
    title: str,
    info_lines: list[str],
    headers: list[str],
    rows: list[list[str]],
    filename_hint: str,
) -> bool:
    path = _choose_docx_path(parent, filename_hint)
    if not path:
        return False

    parent_dir = os.path.dirname(path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    if Document is not None:
        document = Document()
        _fill_header(document, title, info_lines)
        _export_rows_table(document, headers, rows)
        document.core_properties.title = title
        document.core_properties.subject = "СИРС-5.1 АСО Словесно-логическое мышление"
        document.save(path)
    else:
        xml = _build_simple_document_xml(title, info_lines, headers, rows)
        _save_report_docx_zipfile(path, xml)

    QMessageBox.information(parent, "Экспорт в Word", f"Файл сохранён:\n{path}")
    return True


def export_report_to_word_com(
    parent: QWidget,
    *,
    title: str,
    info_lines: list[str],
    headers: list[str],
    rows: list[list[str]],
    filename_hint: str,
) -> bool:
    """Сохраняет отчёт в .docx без Microsoft Word."""
    try:
        return _save_report_docx(
            parent,
            title=title,
            info_lines=info_lines,
            headers=headers,
            rows=rows,
            filename_hint=filename_hint,
        )
    except Exception as exc:
        QMessageBox.warning(
            parent,
            "Экспорт в Word",
            f"Не удалось сохранить отчёт:\n{exc}",
        )
        return False


def _parse_period_date(date_str: str) -> datetime | None:
    # Ожидаем "dd.MM.yyyy".
    date_str = (date_str or "").strip()
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str[:10], "%d.%m.%Y")
    except Exception:
        return None


def _fmt_time(sec: int) -> str:
    sec = max(0, int(sec))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}"


def export_period_report_to_word(
    parent: QWidget,
    *,
    work_type: str,
    report_name: str,
    kind_is_report: bool,
    period_start: str,
    period_end: str,
    level_name: str,
    address_text: str,
    user_name: str,
    extra_flags: dict[str, bool] | None = None,
    top_n: str = "all",
    score_limit: int = 0,
) -> bool:
    """Формирование отчета по выбранному периоду (упрощённая версия для клона)."""
    start_dt = _parse_period_date(period_start)
    end_dt = _parse_period_date(period_end)

    # Параметры для шапки.
    info_lines: list[str] = []
    if address_text:
        info_lines.append(address_text)
    if level_name:
        info_lines.append(f"Уровень: {level_name}")
    if start_dt and end_dt:
        info_lines.append(f"Период: {period_start} — {period_end}")
    info_lines.append(f"Тип: {'Отчет' if kind_is_report else 'Диаграмма'}")
    info_lines.append(f"Отчет: {report_name}")
    if extra_flags:
        if extra_flags.get("avg_grade"):
            info_lines.append("Опция: показывать среднюю оценку")
        if extra_flags.get("show_unsolved"):
            info_lines.append("Опция: показывать нерешенные задачи")

    # Для отчёта формируем табличные данные.
    headers: list[str] = []
    rows: list[list[str]] = []

    if work_type == "olympiad":
        attempts = load_attempts(user_name)
        for att in attempts:
            started = (att.get("started_at", "") or "")[:10]
            adt = _parse_period_date(started)
            if start_dt and adt and adt.date() < start_dt.date():
                continue
            if end_dt and adt and adt.date() > end_dt.date():
                continue
            grade_val = int(att.get("grade", 0) or 0)
            if score_limit and grade_val < score_limit:
                continue

            headers = [
                "Дата",
                "Оценка",
                "Правильность (%)",
                "Время решения",
                "Эффективность",
            ]
            rows.append(
                [
                    started,
                    str(grade_val),
                    str(att.get("correct_pct", "")),
                    _fmt_time(int(att.get("total_time_sec", 0))),
                    str(att.get("efficiency", "")),
                ]
            )
        if top_n in {"10", "100", "1000"}:
            rows = rows[: int(top_n)]

    elif work_type in ("diag", "self"):
        entry = {}
        try:
            root = Path(__file__).resolve().parents[1]
            path = root / "data" / "task_type_progress.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            entry = ((data.get("users", {}) or {}).get(user_name, {}) or {})
        except Exception:
            entry = {}

        headers = ["Тип задачи", "Оценка"]
        for task_type, grade in sorted(entry.items(), key=lambda x: str(x[0])):
            rows.append([str(task_type), str(int(grade))])

    else:
        try:
            grades = get_user_grades(user_name)
        except Exception:
            grades = {}
        headers = ["Урок", "Оценка"]
        for lesson_id, grade in sorted(grades.items(), key=lambda x: str(x[0])):
            rows.append([str(lesson_id), str(int(grade))])

    # Если данных нет — всё равно создаём пустой документ.
    if not headers:
        headers = ["Пусто"]
        rows = [[""]]

    safe_name = (report_name or "report").replace("/", "-").replace("\\", "-")
    filename_hint = f"Отчет_{work_type}_{safe_name}.docx"

    return export_report_to_word_com(
        parent,
        title="СИРС-5.1 АСО — Ведомость/Отчет",
        info_lines=info_lines,
        headers=headers,
        rows=rows,
        filename_hint=filename_hint,
    )

