from __future__ import annotations

import re
import textwrap
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from gost_frame import setup_gost_headers


ROOT = Path(__file__).resolve().parent.parent
DIAG = ROOT / "docs" / "diagrams"
SHOTS = ROOT / "docs" / "screenshots"
if not SHOTS.exists():
    SHOTS = ROOT / "app" / "build" / "screenshots"
OUT = ROOT / "docs" / "Пояснительная_записка_АРМ_аквапарка.docx"
ASSIGNMENT_DOCX = ROOT / "docs" / "Бланк_задания_Клименко.docx"

FONT = "Times New Roman"
CODE_FONT = "Courier New"
BODY_SIZE = 13
TABLE_SIZE = 11
CAPTION_SIZE = 13
TEXT_WIDTH_CM = 17.4
# Количество листов ПЗ без учёта приложений (уточняется после вёрстки).
TITLE_PAGES = 57
APPENDIX_VOLUME = "17 МБайт"
# Номера страниц в содержании приложений (уточняются после вёрстки).
APPENDIX_A_PAGES = {
    "Аннотация": 59,
    "Содержание": 60,
    "А.1 Репозиторий проекта": 61,
    "А.2 Структура проекта": 61,
    "А.3 Назначение корневых каталогов": 61,
    "А.4 Ссылка на репозиторий и QR-код": 62,
    "А.5 Порядок проверки материалов": 62,
}
APPENDIX_B_PAGES = {
    "Аннотация": 65,
    "Содержание": 66,
    "Б.1 Установка и первый запуск": 67,
    "Б.2 Главный экран": 67,
    "Б.3 Работа с происшествиями": 67,
    "Б.4 Зоны": 67,
    "Б.5 Смены": 68,
    "Б.6 Отчёты и экспорт": 68,
    "Б.7 Настройки и обслуживание": 68,
    "Б.8 Типовые проблемы и способы их устранения": 69,
}

CHAPTER = {"label": "", "table": 0, "figure": 0, "h2": "", "h3": 0}


# ---------------------------------------------------------------------------
#  Вспомогательные функции оформления
# ---------------------------------------------------------------------------

def clean_text(value) -> str:
    """Убирает длинные тире и стрелки из текста пояснительной записки."""
    text = str(value)
    for source, target in ((" — ", " - "), (" – ", " - "),
                           ("—", "-"), ("–", "-"),
                           ("→", "-"), ("←", "-"), ("↔", "-")):
        text = text.replace(source, target)
    return text


def set_chapter(label: str) -> None:
    CHAPTER["label"] = label
    CHAPTER["table"] = 0
    CHAPTER["figure"] = 0
    CHAPTER["h2"] = ""
    CHAPTER["h3"] = 0


def chapter_label(text: str) -> str:
    upper = clean_text(text).strip().upper()
    match = re.match(r"^(\d+)\b", upper)
    if match:
        return match.group(1)
    match = re.search(r"ПРИЛОЖЕНИЕ\s+([А-ЯA-Z])", upper)
    if match:
        return match.group(1)
    return ""


def set_run_font(run, size: float = BODY_SIZE, bold: bool | None = None,
                 italic: bool | None = None, color: RGBColor | None = None,
                 font: str = FONT) -> None:
    run.font.name = font
    run.font.size = Pt(size)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), font)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def ensure_paragraph_style(doc: Document, name: str):
    try:
        return doc.styles[name]
    except KeyError:
        return doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)


def format_style(style, *, size: float, bold: bool = False,
                 before: float = 0, after: float = 0,
                 first: float = 1.5, left: float = 0,
                 align=WD_ALIGN_PARAGRAPH.JUSTIFY, line: float = 1.2,
                 font: str = FONT, keep_next: bool = False) -> None:
    style.font.name = font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    pf = style.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.first_line_indent = Cm(first)
    pf.left_indent = Cm(left)
    pf.line_spacing = line
    pf.alignment = align
    pf.keep_with_next = keep_next
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), font)


def setup_styles(doc: Document) -> None:
    format_style(doc.styles["Normal"], size=BODY_SIZE, before=0, after=0,
                 first=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line=1.2)

    # Заголовок раздела: 13 пт, полужирный, с абзацного отступа 1,5 см;
    # продолжение заголовка выравнивается по началу первой буквы.
    format_style(doc.styles["Heading 1"], size=BODY_SIZE, bold=True, before=0,
                 after=39, first=0, left=1.5, align=WD_ALIGN_PARAGRAPH.LEFT,
                 line=1.2, keep_next=True)
    doc.styles["Heading 1"].font.all_caps = False
    doc.styles["Heading 1"].paragraph_format.page_break_before = True

    for name in ("Heading 2", "Heading 3"):
        format_style(doc.styles[name], size=BODY_SIZE, bold=True, before=39,
                     after=39, first=0, left=1.5,
                     align=WD_ALIGN_PARAGRAPH.LEFT,
                     line=1.2, keep_next=True)

    table_caption = ensure_paragraph_style(doc, "TableCaption")
    format_style(table_caption, size=CAPTION_SIZE, before=0, after=0,
                 first=0, align=WD_ALIGN_PARAGRAPH.CENTER, line=1.2,
                 keep_next=True)

    figure_caption = ensure_paragraph_style(doc, "FigureCaption")
    format_style(figure_caption, size=CAPTION_SIZE, before=0, after=0,
                 first=0, align=WD_ALIGN_PARAGRAPH.CENTER, line=1.2)

    code = ensure_paragraph_style(doc, "CodeBlock")
    format_style(code, size=BODY_SIZE, before=0, after=0, first=0, left=1.5,
                 align=WD_ALIGN_PARAGRAPH.LEFT, line=1.2, font=CODE_FONT)

    for left, name in zip((0.0, 0.46, 0.92), ("toc 1", "toc 2", "toc 3")):
        style = ensure_paragraph_style(doc, name)
        format_style(style, size=BODY_SIZE, before=0, after=0, first=0,
                     left=left, align=WD_ALIGN_PARAGRAPH.LEFT, line=1.2)
        for auto in style.element.findall(qn("w:autoRedefine")):
            style.element.remove(auto)

    for name in ("Normal", "Heading 1", "Heading 2", "Heading 3",
                 "TableCaption", "FigureCaption", "CodeBlock"):
        rpr = doc.styles[name].element.get_or_add_rPr()
        lang = OxmlElement("w:lang")
        lang.set(qn("w:val"), "ru-RU")
        lang.set(qn("w:eastAsia"), "ru-RU")
        rpr.append(lang)


def configure_section(section, bottom: float = 3.0) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(bottom)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(1.0)
    section.header_distance = Cm(0.5)
    section.footer_distance = Cm(0.5)


def configure_appendix_section(section) -> None:
    """Поля и колонтитулы приложений по образцу кафедры."""
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(1.0)
    section.header_distance = Cm(0.7)
    section.footer_distance = Cm(0.7)


def set_page_border(section) -> None:
    """Тонкая рамка по краям листа (как на образце титульного листа)."""
    sect_pr = section._sectPr
    for old in sect_pr.findall(qn("w:pgBorders")):
        sect_pr.remove(old)
    borders = OxmlElement("w:pgBorders")
    borders.set(qn("w:offsetFrom"), "page")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "12")
        el.set(qn("w:space"), "24")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    sect_pr.insert_element_before(
        borders, "w:lnNumType", "w:pgNumType", "w:cols", "w:formProt",
        "w:vAlign", "w:noEndnote", "w:titlePg", "w:textDirection",
        "w:bidi", "w:rtlGutter", "w:docGrid", "w:printerSettings",
        "w:sectPrChange")


def add_field(paragraph, instruction: str, placeholder: str = "",
              size: float = 11) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(text)
    run._r.append(end)
    set_run_font(run, size)


def add_toc(doc: Document) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(0)
    add_field(paragraph, r'TOC \o "1-3" \h \z \u',
              "Содержание обновляется при открытии документа (F9).", size=13)


def add_paragraph(doc: Document, text: str, *, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                  indent: bool = True, size: float = BODY_SIZE, bold: bool = False,
                  italic: bool = False, space_after: float = 0) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(1.5 if indent else 0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.2
    run = p.add_run(clean_text(text))
    set_run_font(run, size, bold=bold, italic=italic)


def add_empty_line(doc: Document, size: float = BODY_SIZE) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    run = p.add_run("")
    set_run_font(run, size)


def add_bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(1.5)
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.2
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        text = clean_text(item).rstrip()
        if text.endswith(";"):
            text = text[:-1] + ","
        run = p.add_run("- " + text)
        set_run_font(run, BODY_SIZE)


def add_caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="TableCaption")
    run = p.add_run(text)
    set_run_font(run, CAPTION_SIZE)


def _set_picture_border(inline_shape) -> None:
    """Тонкая рамка 1 px вокруг рисунка."""
    sp_pr = inline_shape._inline.graphic.graphicData.pic.spPr
    for old in sp_pr.findall(qn("a:ln")):
        sp_pr.remove(old)
    ln = OxmlElement("a:ln")
    ln.set("w", "9525")
    solid = OxmlElement("a:solidFill")
    color = OxmlElement("a:srgbClr")
    color.set("val", "000000")
    solid.append(color)
    ln.append(solid)
    sp_pr.append(ln)


def add_figure(doc: Document, image: Path, caption: str, width_cm: float) -> None:
    add_empty_line(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    inline = p.add_run().add_picture(str(image), width=Cm(width_cm))
    _set_picture_border(inline)

    match = re.match(r"^Рисунок\s*\d+(?:\.\d+)?\s*[-—–]\s*(.+)$", caption)
    title = match.group(1) if match else re.sub(r"^Рисунок\s*[-—–]?\s*", "", caption)
    title = clean_text(title)
    CHAPTER["figure"] += 1
    number = f"{CHAPTER['label']}.{CHAPTER['figure']}" if CHAPTER["label"] else str(CHAPTER["figure"])
    p = doc.add_paragraph(style="FigureCaption")
    run = p.add_run(f"Рисунок {number} – {title}")
    set_run_font(run, CAPTION_SIZE)
    add_empty_line(doc)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text: str, size: float, bold: bool = False,
                  align=WD_ALIGN_PARAGRAPH.LEFT) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    run = p.add_run(clean_text(text))
    set_run_font(run, size, bold=bold)


def add_table(doc: Document, headers: list[str], rows: list[list[str]],
              widths: list[float] | None = None, *, sizes: float = TABLE_SIZE,
              caption: str | None = None, center_cols: set[int] | None = None,
              continuation: bool = False) -> None:
    if not continuation:
        add_empty_line(doc)

    if caption:
        match = re.match(r"^Таблица\s*\d*(?:\.\d+)?\s*[-—–]\s*(.+)$", caption)
        title = match.group(1) if match else re.sub(r"^Таблица\s*[-—–]?\s*", "", caption)
        if not continuation:
            CHAPTER["table"] += 1
        number = f"{CHAPTER['label']}.{CHAPTER['table']}" if CHAPTER["label"] else str(CHAPTER["table"])
        if continuation:
            add_caption(doc, f"Продолжение таблицы {number}")
            doc.paragraphs[-1].paragraph_format.page_break_before = True
        else:
            add_caption(doc, f"Таблица {number} – {clean_text(title)}")

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    header_cells = table.rows[0].cells
    for index, title in enumerate(headers):
        set_cell_text(header_cells[index], title, TABLE_SIZE, bold=True,
                      align=WD_ALIGN_PARAGRAPH.CENTER)
        shade_cell(header_cells[index], "E7E6E6")

    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)

    for row in rows:
        cells = table.add_row().cells
        row_pr = table.rows[-1]._tr.get_or_add_trPr()
        row_pr.append(OxmlElement("w:cantSplit"))
        for index, value in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.CENTER if center_cols and index in center_cols \
                else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(cells[index], str(value), TABLE_SIZE, align=align)

    if widths:
        scale = TEXT_WIDTH_CM / sum(widths)
        widths = [width * scale for width in widths]
    else:
        widths = [TEXT_WIDTH_CM / len(headers)] * len(headers)

    table.autofit = False
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)
        for row in table.rows:
            row.cells[index].width = Cm(width)

    for row_index, row in enumerate(table.rows):
        keep = row_index < len(table.rows) - 1
        row.height = Cm(0.8)
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = keep

    add_empty_line(doc)


def wrap_code_line(line: str, limit: int = 54) -> list[str]:
    if not line.strip():
        return [""]
    if len(line) <= limit:
        return [line]
    indent = len(line) - len(line.lstrip(" "))
    subsequent = " " * min(indent + 4, 16)
    wrapped = textwrap.wrap(
        line.strip(), width=limit, initial_indent=" " * indent,
        subsequent_indent=subsequent,
        break_long_words=False, break_on_hyphens=False,
        replace_whitespace=False,
    )
    return wrapped or [line]


def add_code(doc: Document, text: str) -> None:
    add_empty_line(doc)
    p = doc.add_paragraph(style="CodeBlock")
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(1.5)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.keep_together = True

    lines: list[str] = []
    for raw in text.splitlines():
        lines.extend(wrap_code_line(raw.rstrip()))

    for index, line in enumerate(lines):
        run = p.add_run(line)
        set_run_font(run, BODY_SIZE, font=CODE_FONT)
        if index < len(lines) - 1:
            run.add_break()
    add_empty_line(doc)


def h1(doc: Document, text: str, new_page: bool = True) -> None:
    set_chapter(chapter_label(text))
    heading = doc.add_paragraph(style="Heading 1")
    heading.paragraph_format.page_break_before = new_page
    run = heading.add_run(clean_text(text))
    set_run_font(run, BODY_SIZE, bold=True)


def h2(doc: Document, text: str) -> None:
    heading = doc.add_paragraph(style="Heading 2")
    if len(doc.paragraphs) >= 2 and doc.paragraphs[-2].style.name == "Heading 1":
        doc.paragraphs[-2].paragraph_format.space_after = Pt(26)
        heading.paragraph_format.space_before = Pt(0)
    run = heading.add_run(clean_text(text))
    set_run_font(run, BODY_SIZE, bold=True)
    match = re.match(r"^(\d+(?:\.\d+)+)", text.strip())
    CHAPTER["h2"] = match.group(1) if match else ""
    CHAPTER["h3"] = 0


def h3(doc: Document, text: str) -> None:
    title = clean_text(text).strip()
    if not re.match(r"^\d", title) and CHAPTER.get("h2"):
        CHAPTER["h3"] = CHAPTER.get("h3", 0) + 1
        title = f"{CHAPTER['h2']}.{CHAPTER['h3']} {title}"
    heading = doc.add_paragraph(style="Heading 3")
    if len(doc.paragraphs) >= 2 and doc.paragraphs[-2].style.name == "Heading 2":
        heading.paragraph_format.space_before = Pt(0)
    run = heading.add_run(title)
    set_run_font(run, BODY_SIZE, bold=True)


def appendix_heading(
    doc: Document,
    text: str,
    *,
    new_page: bool = False,
    before: float = 24,
    after: float = 12,
) -> None:
    """Заголовок приложения в стиле образца (Times New Roman 13, полужирный)."""
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Cm(1.5)
    paragraph.paragraph_format.left_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.2
    paragraph.paragraph_format.keep_with_next = True
    if new_page:
        paragraph.paragraph_format.page_break_before = True
    run = paragraph.add_run(clean_text(text))
    set_run_font(run, BODY_SIZE, bold=True)


def _appendix_line(
    doc: Document,
    parts: list[tuple[str, bool]],
    *,
    align=WD_ALIGN_PARAGRAPH.CENTER,
    before: float = 0,
    after: float = 0,
    left_indent: float = 0,
    first_indent: float = 0,
    style: str | None = None,
    bold_all: bool = False,
    size: float = 13,
    page_break: bool = False,
):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(first_indent)
    p.paragraph_format.left_indent = Cm(left_indent)
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.page_break_before = page_break
    if style == "Heading 1":
        p.paragraph_format.keep_with_next = False
    for text, bold in parts:
        run = p.add_run(clean_text(text))
        set_run_font(run, size, bold=bold or bold_all)
    _no_hyphen(p)
    return p


def appendix_title_page(doc: Document, letter: str, kind: str, subline: str) -> None:
    """Титульный лист приложения по образцу «Приложение А пример.docx»."""
    # Заголовок «ПРИЛОЖЕНИЕ А» остается Heading 1, чтобы попасть в содержание ПЗ.
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.page_break_before = False
    p.paragraph_format.keep_with_next = False
    run = p.add_run(f"ПРИЛОЖЕНИЕ {letter}")
    set_run_font(run, 13, bold=False)

    _appendix_line(doc, [("УЧРЕЖДЕНИЕ ОБРАЗОВАНИЯ", False)], before=18)
    _appendix_line(doc, [("«БРЕСТСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ»", False)])
    _appendix_line(doc, [("Кафедра «Интеллектуальные информационные технологии»", False)])
    _appendix_line(doc, [("Разработка мобильного автоматизированного рабочего места "
                          "администратора аквапарка", True)], before=85)
    _appendix_line(doc, [(kind, False)], before=26)
    _appendix_line(doc, [(subline, False)])
    _appendix_line(doc, [("КП.ИИ-28.240162-03 81-00", True)], before=18)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(11.75)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    run = p.add_run("Листов ")
    set_run_font(run, 13)
    add_field(p, " SECTIONPAGES ", "4", size=13)
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(11.75)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    run = p.add_run(f"Объем {APPENDIX_VOLUME}")
    set_run_font(run, 13)

    # Отступ перед таблицей подписей.
    gap = doc.add_paragraph()
    gap.paragraph_format.space_before = Pt(0)
    gap.paragraph_format.space_after = Pt(0)
    gap.paragraph_format.line_spacing = Pt(70)
    gap_run = gap.add_run("")
    set_run_font(gap_run, 1)

    table = doc.add_table(rows=5, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    rows = [
        ("", ""),
        ("Руководитель", "Якимук А. В."),
        ("Выполнил", "Клименко М. С."),
        ("Консультант", "—"),
        ("по ЕСПД", "—"),
    ]
    widths = [7.0, 9.5]
    for ri, (left, right) in enumerate(rows):
        row = table.rows[ri]
        row.height = Cm(0.9)
        for ci, text in enumerate((left, right)):
            cell = row.cells[ci]
            cell.width = Cm(widths[ci])
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = (WD_ALIGN_PARAGRAPH.RIGHT if ci == 0
                           else WD_ALIGN_PARAGRAPH.LEFT)
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            run = p.add_run(clean_text(text))
            set_run_font(run, 13)
    for ci, width in enumerate(widths):
        table.columns[ci].width = Cm(width)

    _appendix_line(doc, [("2026", False)], before=55)


def appendix_toc_entry(doc: Document, title: str, page: int) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.tab_stops.add_tab_stop(
        Cm(17.8), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    run = p.add_run(f"{clean_text(title)}\t{page}")
    set_run_font(run, 13)


# ---------------------------------------------------------------------------
#  Титульный лист и содержание
# ---------------------------------------------------------------------------

def _no_hyphen(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    suppress = OxmlElement("w:suppressAutoHyphens")
    suppress.set(qn("w:val"), "true")
    p_pr.insert_element_before(
        suppress, "w:spacing", "w:ind", "w:contextualSpacing",
        "w:mirrorIndents", "w:suppressOverlap", "w:jc", "w:textDirection",
        "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl",
        "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")


def title_page(doc: Document) -> None:
    def line(text: str, size: float = 14, bold: bool = False, before: float = 0,
             after: float = 0, align=WD_ALIGN_PARAGRAPH.CENTER,
             left_indent: float = 0.0):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(left_indent)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.0
        _no_hyphen(p)
        run = p.add_run(clean_text(text))
        set_run_font(run, size, bold=bold)
        return p

    line("Министерство образования Республики Беларусь", 14, bold=True)
    line("Учреждение образования", 14, bold=True, before=4)
    line("«Брестский государственный технический университет»", 14, bold=True, before=4)
    line("Кафедра ИИТ", 14, bold=True, before=4)

    line("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", 14, bold=True, before=150)
    line("К КУРСОВОМУ ПРОЕКТУ ПО ДИСЦИПЛИНЕ", 14, before=4)
    line("«Проектирование баз данных»", 14, before=4)
    line("Тема: «Разработка мобильного автоматизированного рабочего места "
         "администратора аквапарка»", 14, bold=True, before=14)
    line("КП.ИИ-28.240162-03 81-00", 14, bold=True, before=14)
    line(f"Листов: {TITLE_PAGES}", 14, bold=True, before=10,
         align=WD_ALIGN_PARAGRAPH.LEFT, left_indent=11.0)

    line("Выполнил:", 14, bold=True, before=80,
         align=WD_ALIGN_PARAGRAPH.LEFT, left_indent=11.0)
    for value in ("Студент 3-го курса,", "ФЭИС,", "Группы ИИ-28", "Клименко М.С."):
        line(value, 14, align=WD_ALIGN_PARAGRAPH.LEFT, left_indent=11.0)
    line("Нормоконтроль:", 14, bold=True,
         align=WD_ALIGN_PARAGRAPH.LEFT, left_indent=11.0)
    line("Якимук А.В.", 14, align=WD_ALIGN_PARAGRAPH.LEFT, left_indent=11.0)
    line("Проверил:", 14, bold=True,
         align=WD_ALIGN_PARAGRAPH.LEFT, left_indent=11.0)
    line("Якимук А.В.", 14, align=WD_ALIGN_PARAGRAPH.LEFT, left_indent=11.0)

    line("Брест 2026", 14, bold=True, before=35)


def review_page(doc: Document) -> None:
    """Заполненная рецензия на обратной стороне титульного листа."""
    def centered(text: str, size: float, bold: bool = False) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(text)
        set_run_font(run, size, bold=bold)

    def line(parts: list[tuple[str, bool]], *, align=WD_ALIGN_PARAGRAPH.LEFT,
             before: float = 0, after: float = 0) -> None:
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.2
        for text, bold in parts:
            run = p.add_run(text)
            set_run_font(run, 13, bold=bold)

    centered("РЕЦЕНЗИЯ", 14, bold=True)
    centered("на курсовой проект", 13, bold=True)
    line([("Студента(ки) ", True), ("Клименко М. С.", False)])
    line([("Группы ", True), ("ИИ-28", False)])
    line([("Выполненного по дисциплине: ", True),
          ("«Проектирование баз данных»", False)])
    line([("На тему: ", True),
          ("«Разработка мобильного автоматизированного рабочего места "
           "администратора аквапарка»", False)])

    rows = [
        ("Соответствие содержания курсовой работы заданию", "", False),
        ("Введение", "", False),
        ("Соответствие разделов ПЗ бланку задания", "", False),
        ("Наличие ссылок на первоисточники", "", False),
        ("Количество использованных первоисточников", "", False),
        ("Соответствие оформления иллюстраций, формул, таблиц", "", False),
        ("Наличие приложений", "", False),
        ("Наличие выводов и предложений в курсовой работе", "", False),
        ("Положительные стороны работы", "Работа выполнена в достаточном объеме", False),
        ("Соответствие оформления ГОСТу", "", False),
        ("Недостатки и ошибки", "", False),
        ("Программа", "", False),
        ("Оценка ", "", False),
    ]
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [12.0, 4.5]
    for index, (left, right, bold) in enumerate(rows):
        row = table.rows[index]
        for col, text in enumerate((left, right)):
            cell = row.cells[col]
            cell.width = Cm(widths[col])
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = (WD_ALIGN_PARAGRAPH.JUSTIFY if col == 0
                           else WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.2
            run = p.add_run(text)
            set_run_font(run, 13, bold=bold)
    for col, width in enumerate(widths):
        table.columns[col].width = Cm(width)

    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.tab_stops.add_tab_stop(
        Cm(17.0), WD_TAB_ALIGNMENT.RIGHT)
    run = p.add_run("Руководитель курсового проекта\tЯкимук А. В.")
    set_run_font(run, 13)
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    run = p.add_run("Дата")
    set_run_font(run, 13)

def _prepare_assignment_content(doc: Document, elements) -> None:
    """Копирует элементы бланка задания в ПЗ, сохраняя шрифт 12 пт."""
    body = doc.element.body
    sect_pr = body.find(qn("w:sectPr"))
    for element in elements:
        copied = deepcopy(element)
        for tbl_style in copied.iter(qn("w:tblStyle")):
            if tbl_style.get(qn("w:val")) == "a5":
                tbl_style.set(qn("w:val"), "AssignTableStyle")
        # Параметры абзацев бланка не должны наследовать абзацный отступ
        # и интервалы стиля Normal пояснительной записки.
        for paragraph in copied.iter(qn("w:p")):
            ppr = paragraph.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr")
                paragraph.insert(0, ppr)
            spacing = ppr.find(qn("w:spacing"))
            if spacing is None:
                spacing = OxmlElement("w:spacing")
                ppr.insert_element_before(
                    spacing, "w:ind", "w:contextualSpacing",
                    "w:mirrorIndents", "w:suppressOverlap", "w:jc",
                    "w:textDirection", "w:textAlignment",
                    "w:textboxTightWrap", "w:outlineLvl", "w:divId",
                    "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")
            spacing.set(qn("w:before"), "0")
            spacing.set(qn("w:after"), "0")
            spacing.set(qn("w:line"), "240")
            spacing.set(qn("w:lineRule"), "auto")
            ind = ppr.find(qn("w:ind"))
            if ind is None:
                ind = OxmlElement("w:ind")
                ind.set(qn("w:firstLine"), "0")
                ppr.insert_element_before(
                    ind, "w:contextualSpacing", "w:mirrorIndents",
                    "w:suppressOverlap", "w:jc", "w:textDirection",
                    "w:textAlignment", "w:textboxTightWrap",
                    "w:outlineLvl", "w:divId", "w:cnfStyle",
                    "w:rPr", "w:sectPr", "w:pPrChange")
            jc = ppr.find(qn("w:jc"))
            if jc is None:
                jc = OxmlElement("w:jc")
                jc.set(qn("w:val"), "left")
                ppr.insert_element_before(
                    jc, "w:textDirection", "w:textAlignment",
                    "w:textboxTightWrap", "w:outlineLvl", "w:divId",
                    "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")
        for run in copied.iter(qn("w:r")):
            rpr = run.find(qn("w:rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr")
                run.insert(0, rpr)
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                rpr.insert(0, rfonts)
            for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rfonts.set(qn(attr), FONT)
            if rpr.find(qn("w:sz")) is None:
                sz = OxmlElement("w:sz")
                sz.set(qn("w:val"), "24")
                rpr.append(sz)
            if rpr.find(qn("w:szCs")) is None:
                sz_cs = OxmlElement("w:szCs")
                sz_cs.set(qn("w:val"), "24")
                rpr.append(sz_cs)
        if sect_pr is not None:
            body.insert(body.index(sect_pr), copied)
        else:
            body.append(copied)


def assignment_sheet(doc: Document) -> None:
    """Вставляет заполненный бланк задания после рецензии (2 листа, без колонтитулов)."""
    template = Document(str(ASSIGNMENT_DOCX))
    # Табличный стиль бланка с уменьшенными внутренними полями ячеек.
    style = template.styles.element.find(
        ".//" + qn("w:style") + "[@" + qn("w:styleId") + "='a5']"
    )
    if style is not None and doc.styles.element.find(
        ".//" + qn("w:style") + "[@" + qn("w:styleId") + "='AssignTableStyle']"
    ) is None:
        style_copy = deepcopy(style)
        style_copy.set(qn("w:styleId"), "AssignTableStyle")
        name = style_copy.find(qn("w:name"))
        if name is not None:
            name.set(qn("w:val"), "AssignTableStyle")
        doc.styles.element.append(style_copy)

    page1: list = []
    page2: list = []
    current = page1
    for child in list(template.element.body):
        tag = child.tag
        if tag == qn("w:sectPr"):
            continue
        ppr = child.find(qn("w:pPr"))
        if tag == qn("w:p") and ppr is not None and ppr.find(qn("w:sectPr")) is not None:
            current = page2
            continue
        current.append(child)

    section1 = doc.add_section(WD_SECTION.NEW_PAGE)
    section1.page_width = Cm(21.0)
    section1.page_height = Cm(29.7)
    section1.top_margin = Cm(2.0)
    section1.bottom_margin = Cm(1.3)
    section1.left_margin = Cm(3.0)
    section1.right_margin = Cm(1.5)
    section1.header_distance = Cm(0.5)
    section1.footer_distance = Cm(0.3)
    _prepare_assignment_content(doc, page1)

    section2 = doc.add_section(WD_SECTION.NEW_PAGE)
    section2.page_width = Cm(21.0)
    section2.page_height = Cm(29.7)
    section2.top_margin = Cm(2.0)
    section2.bottom_margin = Cm(1.3)
    section2.left_margin = Cm(1.5)
    section2.right_margin = Cm(3.0)
    section2.header_distance = Cm(0.5)
    section2.footer_distance = Cm(0.3)
    _prepare_assignment_content(doc, page2)


# ---------------------------------------------------------------------------
#  Введение
# ---------------------------------------------------------------------------

def introduction(doc: Document) -> None:
    h1(doc, "Введение", new_page=False)
    add_paragraph(doc,
        "Аквапарк — сложный объект с высокой плотностью посетителей, "
        "несколькими функциональными зонами, инженерным оборудованием и "
        "необходимостью оперативно реагировать на нештатные ситуации. "
        "Администратор смены ежедневно контролирует загрузку бассейнов и горок, "
        "регистрирует происшествия, распределяет смены персонала и готовит "
        "отчётность. При бумажном или табличном учёте информация о происшествии "
        "теряется между сменами, а поиск нужной записи занимает минуты, тогда как "
        "в критической ситуации счёт идёт на секунды.")
    add_paragraph(doc,
        "Автоматизация рабочего места администратора позволяет сосредоточить "
        "оперативные данные в единой базе, обеспечить их целостность на уровне "
        "СУБД и предоставить сотруднику удобный мобильный инструмент. Мобильный "
        "формат особенно удобен: администратор перемещается по территории "
        "аквапарка и может зарегистрировать происшествие непосредственно на месте, "
        "не возвращаясь к стационарному компьютеру.")
    add_paragraph(doc,
        "Цель курсового проекта — разработать мобильное автоматизированное "
        "рабочее место администратора аквапарка на платформе Android с локальной "
        "реляционной базой данных SQLite, обеспечивающее регистрацию и обработку "
        "происшествий, контроль зон и смен, формирование отчётов и экспорт данных.")
    add_paragraph(doc, "Для достижения цели решены следующие задачи:")
    add_bullets(doc, [
        "проанализирована предметная область аквапарка, выделены сущности, "
        "бизнес-процессы и правила предметной области;",
        "сформулированы функциональные и нефункциональные требования, построены "
        "пользовательские сценарии;",
        "спроектирована нормализованная до третьей нормальной формы база данных "
        "из десяти таблиц, построены модель «сущность - связь» и логическая модель;",
        "разработаны SQL-скрипты создания схемы, наполнения, запросов и отчётов, "
        "реализованы триггеры, представления и обоснованный индекс;",
        "реализовано мобильное приложение на Kotlin с интерфейсом Jetpack Compose "
        "Material 3, доступом к SQLite через параметризованные запросы и транзакции;",
        "проведено автоматизированное тестирование базы данных и приложения, "
        "подготовлены протоколы и экранные формы;",
        "оформлена пояснительная записка и инструкция пользователя.",
    ])
    add_paragraph(doc,
        "Объект исследования — деятельность администратора аквапарка по "
        "оперативному управлению сменой. Предмет исследования — информационные "
        "процессы регистрации происшествий, контроля зон, планирования смен и "
        "отчётности, а также методы их автоматизации средствами реляционной СУБД.")
    add_paragraph(doc,
        "Практическая значимость работы состоит в готовом к установке APK-файле, "
        "работающем автономно без сервера, и в воспроизводимом наборе SQL-скриптов "
        "и тестов, которые можно повторно использовать в учебном процессе.")
    add_paragraph(doc,
        "При выполнении работы применялись методы системного анализа предметной "
        "области, концептуального и логического проектирования баз данных, "
        "нормализации отношений, а также тестирования программного обеспечения. "
        "Проектирование велось от модели «сущность - связь» к реляционной схеме и "
        "далее к программной реализации, что позволило сохранить согласованность "
        "требований, структуры данных и пользовательского интерфейса.")
    add_paragraph(doc,
        "Информационную базу составили учебные и методические материалы по "
        "проектированию баз данных, документация по языку SQL, руководства по "
        "платформе Android и системе сборки Gradle, а также наблюдения за работой "
        "администратора аквапарка. Все эксперименты выполнялись на локальной базе "
        "данных, поэтому результаты воспроизводимы без подключения к внешним "
        "сервисам.")
    add_paragraph(doc,
        "Основные результаты работы проверены автоматическими тестами базы "
        "данных, слоя доступа к данным и интерфейса. Итоговый проект собран в виде "
        "устанавливаемого пакета приложения, а исходный код, скрипты и документация "
        "размещены в открытом репозитории.")
    add_paragraph(doc,
        "Пояснительная записка состоит из введения, пяти разделов, заключения, "
        "списка использованных источников и двух приложений. В первом разделе "
        "анализируется предметная область и формулируются требования, во "
        "втором проектируется база данных, в третьем описывается SQL-реализация, "
        "в четвёртом - архитектура и экраны приложения, в пятом - методика и "
        "результаты тестирования. Приложение А содержит сведения о репозитории "
        "и структуре проекта, приложение Б - руководство пользователя.")


# ---------------------------------------------------------------------------
#  Раздел 1
# ---------------------------------------------------------------------------

def chapter_analysis(doc: Document) -> None:
    h1(doc, "1 Анализ предметной области")

    h2(doc, "1.1 Характеристика объекта автоматизации")
    add_paragraph(doc,
        "В качестве объекта рассматривается аквапарк «Волна» — крытый "
        "развлекательный комплекс, включающий два бассейна, две горки, СПА-зону, "
        "детский городок, главный холл и зону отдыха. Суммарная вместимость зон — "
        "около 420 человек. Штат насчитывает 16 сотрудников: администраторы, "
        "старший администратор, спасатели, операторы видеонаблюдения, техники по "
        "оборудованию и кассир.")
    add_paragraph(doc,
        "Основные бизнес-процессы, влияющие на работу администратора смены:")
    add_bullets(doc, [
        "регистрация и обработка происшествий: падений, скоплений людей, "
        "нарушений правил, отказов оборудования, потери детей, случаев, требующих "
        "медицинской помощи;",
        "контроль текущей загрузки зон и сравнение числа посетителей с "
        "вместимостью;",
        "планирование смен сотрудников с учётом должности, зоны и занятости;",
        "контроль сроков проверки оборудования (камер, насосов, датчиков, "
        "освещения);",
        "формирование оперативной, сводной и проблемной отчётности за период.",
    ])
    add_paragraph(doc,
        "Особенность предметной области — высокая цена ошибки и необходимость "
        "сохранять историю. Происшествие нельзя бесследно удалить: оно служит "
        "основанием для разбора, страховых и надзорных процедур. Поэтому в "
        "проекте реализована модель с неизменяемыми ключевыми реквизитами "
        "происшествия и полным журналом событий.")

    h2(doc, "1.2 Роли пользователей и бизнес-процессы")
    add_paragraph(doc,
        "В полномасштабной системе можно выделить несколько ролей. В рамках "
        "курсового проекта реализован локальный однопользовательский АРМ "
        "администратора смены (Смирнова А. В., идентификатор 1). Остальные "
        "сотрудники присутствуют в базе как исполнители и авторы событий, но не "
        "являются пользователями приложения. Роли пользователей и их функции "
        "приведены в таблице 1.1.")
    add_table(doc,
        ["Роль", "Основные функции", "Реализация в проекте"],
        [
            ["Администратор смены", "Регистрация и обработка происшествий, контроль "
             "зон, смены, отчёты, экспорт CSV", "Полный доступ (единственный пользователь)"],
            ["Старший администратор", "Разбор сложных случаев, контроль работы смены",
             "Участвует как автор событий и ответственный"],
            ["Спасатель", "Устранение происшествий на воде, фиксация решения",
             "Справочник сотрудников, автор событий"],
            ["Техник", "Проверка и обслуживание оборудования",
             "Справочник сотрудников, журнал проверок"],
            ["Оператор видеонаблюдения", "Выявление происшествий по камерам",
             "Справочник сотрудников, автор регистрации"],
        ],
        widths=[3.6, 7.6, 5.8], caption="Таблица 1 — Роли пользователей",
        sizes=9.5)
    add_paragraph(doc,
        "Ниже приведены три ключевых пользовательских сценария, покрывающих "
        "основные функции АРМ.")

    h3(doc, "Регистрация и обработка происшествия")
    add_paragraph(doc,
        "Администратор открывает главный экран и нажимает «Происшествие». В форме "
        "выбирает зону (например, «Бассейн „Волна“»), тип «Человек в воде вне зоны "
        "контроля», при необходимости указывает оборудование, критичность "
        "автоматически устанавливается равной 3, вводит описание. После нажатия "
        "«Зарегистрировать» приложение одной транзакцией создаёт запись в "
        "таблице происшествий и событие создания в журнале событий. Открывается карточка "
        "происшествия. Администратор нажимает «Взять в работу», затем «Зафиксировать "
        "решение» и вводит текст решения. После проверки результата он закрывает "
        "происшествие. Каждый переход статуса фиксируется в истории.")

    h3(doc, "Контроль загрузки зон и формирование отчёта")
    add_paragraph(doc,
        "На главном экране администратор видит количество открытых происшествий, "
        "число происшествий высокой критичности, перегруженных зон и просроченных "
        "проверок. Перейдя в раздел «Зоны», он просматривает загрузку каждой зоны в "
        "процентах; при необходимости меняет вместимость или статус. В разделе "
        "«Отчёты» выбирает сводный отчёт, задаёт период (например, 30 дней) и "
        "получает количество происшествий по зонам, среднее время решения и пик "
        "посещаемости. Отчёт выгружается в CSV и передаётся руководителю.")

    h3(doc, "Планирование смен и контроль оборудования")
    add_paragraph(doc,
        "В разделе «Смены» администратор просматривает неделю, переключается на "
        "следующую и назначает смену: выбирает активного сотрудника, зону, дату, "
        "время начала и длительность. База данных отклоняет пересечение смен и "
        "назначение неактивному сотруднику. В проблемном отчёте администратор "
        "видит оборудование, проверенное более 30 дней назад, и открытые "
        "происшествия старше заданного порога, после чего планирует работу техника.")

    h2(doc, "1.3 Проблемы существующего учёта")
    add_paragraph(doc,
        "Анализ деятельности аквапарка позволил выделить типичные недостатки "
        "бумажного и табличного учёта:")
    add_bullets(doc, [
        "записи о происшествиях ведутся в журнале и частично в электронных "
        "таблицах, данные дублируются и расходятся;",
        "поиск происшествия по дате, зоне или типу занимает несколько минут, "
        "история обработки восстанавливается по памяти;",
        "нет автоматической проверки допустимости действий: можно закрыть "
        "происшествие, не зафиксировав решение, или назначить две смены одному "
        "сотруднику;",
        "отчёты готовятся вручную, содержат арифметические ошибки и не позволяют "
        "быстро сравнить зоны;",
        "отсутствует контроль сроков проверки оборудования.",
    ])

    h2(doc, "1.4 Функциональные требования")
    add_paragraph(doc,
        "На основе анализа сформулированы проверяемые функциональные требования. "
        "Каждое требование имеет идентификатор и способ проверки, что позволяет "
        "проследить его реализацию в разделах 3–5. Функциональные требования "
        "приведены в таблице 1.2.")
    add_table(doc,
        ["ID", "Требование", "Способ проверки"],
        [
            ["ФТ-01", "Главный экран показывает открытые происшествия, число "
             "происшествий высокой критичности, перегруженные зоны, просроченные "
             "проверки, число происшествий за сегодня и активных сотрудников",
             "Визуальная проверка, тесты репозитория"],
            ["ФТ-02", "Журнал происшествий поддерживает фильтры по статусу и "
             "минимальной критичности, поиск по зоне, типу и описанию, сортировку "
             "по дате, критичности и длительности",
             "Экран журнала, тесты репозитория"],
            ["ФТ-03", "Регистрация происшествия с выбором зоны и типа из "
             "справочников, необязательным оборудованием, критичностью 1–3 и "
             "описанием 5–500 символов",
             "Экран регистрации, тесты репозитория"],
            ["ФТ-04", "Карточка происшествия содержит полные реквизиты и "
             "хронологическую историю событий", "Экран карточки происшествия"],
            ["ФТ-05", "Поддерживается жизненный цикл: новое, в работе, решено, "
             "закрыто; допускается возврат из состояния «решено» в состояние "
             "«в работе»; недопустимые переходы отклоняются", "Триггер базы данных, тесты репозитория"],
            ["ФТ-06", "Решение и комментарии сохраняются с проверкой длины и "
             "отображаются в истории", "Диалоги ввода, тесты репозитория"],
            ["ФТ-07", "Раздел «Зоны» показывает загрузку в процентах, позволяет "
             "добавлять, изменять и удалять зоны; удаление связано с проверкой "
             "ссылок", "Экран зон, тесты репозитория"],
            ["ФТ-08", "Раздел «Смены» показывает неделю, позволяет назначать и "
             "отменять будущие смены; пересечения и неактивные сотрудники "
             "запрещены", "Экран смен, триггер базы данных"],
            ["ФТ-09", "Три отчёта (оперативный, сводный, проблемный) строятся по "
             "параметрам и выгружаются в CSV", "Экран отчётов, тесты репозитория"],
            ["ФТ-10", "База данных хранится локально, копируется из встроенных ресурсов при "
             "первом запуске, сохраняет изменения и может быть восстановлена",
             "Менеджер базы данных, тесты репозитория"],
            ["ФТ-11", "Ошибочные ситуации сопровождаются понятными сообщениями, "
             "пустые выборки — поясняющим пустым состоянием", "Карточка ошибки, пустое состояние"],
            ["ФТ-12", "Интерфейс локализован на русский язык, даты и время "
             "отображаются в формате dd.MM.yyyy HH:mm", "Форматирование значений, скриншоты"],
        ],
        widths=[2.0, 10.1, 4.9], caption="Таблица 2 — Функциональные требования",
        sizes=9)

    h2(doc, "1.5 Нефункциональные требования")
    add_paragraph(doc,
        "Нефункциональные требования приведены в таблице 1.3.")
    add_table(doc,
        ["ID", "Требование", "Значение / ограничение"],
        [
            ["НФТ-01", "Платформа", "Android 8.0 (уровень API 26) и выше"],
            ["НФТ-02", "Автономность", "Работа без сети; все данные в локальной SQLite"],
            ["НФТ-03", "Объём демонстрационных данных", "не менее 50 операций "
             "(фактически 64 происшествия, 186 событий)"],
            ["НФТ-04", "Время отклика", "не более 1 с на типовой запрос при "
             "демонстрационном объёме"],
            ["НФТ-05", "Надёжность", "транзакции, внешние ключи, триггеры, "
             "проверка целостности успешна"],
            ["НФТ-06", "Удобство", "Material 3, крупные элементы, понятные "
             "сообщения об ошибках, пустые состояния"],
            ["НФТ-07", "Сопровождаемость", "слоистое разделение, отсутствие объектно-реляционного отображения, "
             "параметризованные SQL-запросы"],
            ["НФТ-08", "Локализация", "русский язык интерфейса и отчётов"],
        ],
        widths=[2.2, 4.8, 10.0], caption="Таблица 3 — Нефункциональные требования",
        sizes=9)
    add_paragraph(doc,
        "Перечисленные требования образуют основу для проектирования базы "
        "данных и приложения. Каждое функциональное требование прослеживается "
        "до конкретного экрана, SQL-запроса или автоматического теста, что "
        "позволяет проверить полноту реализации при защите работы. "
        "Нефункциональные требования задают ограничения по платформе, "
        "автономности, объёму данных и времени отклика.")
    add_paragraph(doc,
        "Границы проекта определены сознательно. Приложение работает с локальной "
        "базой данных на одном устройстве и не обменивается данными с сервером, "
        "поэтому в нём нет синхронизации, учётных записей и разграничения прав "
        "на уровне сети. Персональные данные ограничены служебной информацией о "
        "сотрудниках, а сведения о посетителях не сохраняются. Такие ограничения "
        "соответствуют учебному характеру работы и не снижают ценности "
        "полученного результата.")


# ---------------------------------------------------------------------------
#  Раздел 2
# ---------------------------------------------------------------------------

def chapter_design(doc: Document) -> None:
    h1(doc, "2 Проектирование базы данных")

    h2(doc, "2.1 Концептуальная модель")
    add_paragraph(doc,
        "Концептуальная модель отражает сущности предметной области и связи между "
        "ними. Выделены десять сущностей: справочники должностей, типов "
        "происшествий, сотрудники, зоны, оборудование, смены, происшествия, "
        "события истории, замеры посещаемости и проверки оборудования. "
        "Кардинальности связей определены правилами предметной области: один "
        "сотрудник занимает одну должность, но должность может быть у многих "
        "сотрудников; зона содержит много единиц оборудования; происшествие "
        "относится ровно к одной зоне и одному типу; оборудование в происшествии "
        "необязательно; у происшествия много событий истории. Концептуальная "
        "модель показана на рисунке 2.1.")
    add_figure(doc, DIAG / "er.png", "Рисунок 1 — Концептуальная модель «сущность - связь»", 16.5)
    add_paragraph(doc,
        "Связь «происшествие - оборудование» имеет необязательный характер "
        "со стороны происшествия: происшествие может быть не связано с "
        "оборудованием, но одна единица оборудования может фигурировать "
        "во многих происшествиях. При удалении оборудования ссылка в происшествии "
        "обнуляется (правило ON DELETE SET NULL), чтобы не разрушать историю.")

    h2(doc, "2.2 Логическая модель и нормализация")
    add_paragraph(doc,
        "Логическая модель данных показана на рисунке 2.2.")
    add_figure(doc, DIAG / "logical.png", "Рисунок 2 — Логическая модель данных", 16.0)
    add_paragraph(doc,
        "Логическая модель представляет десять отношений с первичными и внешними "
        "ключами. Все таблицы имеют суррогатный первичный ключ целого типа с "
        "автоматическим увеличением, кроме случаев, где достаточно естественного "
        "ключа; для обеспечения уникальности используются ограничения уникальности.")
    add_paragraph(doc,
        "Схема приведена к третьей нормальной форме. Обоснование:")
    add_bullets(doc, [
        "1НФ: все атрибуты атомарны, повторяющихся групп нет; справочные значения "
        "вынесены в отдельные таблицы должностей и типов происшествий;",
        "2НФ: первичные ключи таблиц простые (одно поле), поэтому частичных "
        "зависимостей от части составного ключа быть не может; уникальность "
        "естественных ключей (код, телефон, название, пара «зона и время замера») "
        "обеспечена ограничениями уникальности;",
        "3НФ: отсутствуют транзитивные зависимости. В таблице сотрудников хранится только "
        "ссылка на должность, а название должности - в справочнике должностей; в таблице оборудования хранится "
        "ссылка на зону, а характеристики зоны - в таблице зон; в таблице происшествий хранятся "
        "идентификаторы зоны, типа, оборудования и автора, а их описания - в "
        "соответствующих таблицах;",
        "вычисляемые значения (длительность происшествия, процент загрузки, "
        "просрочка проверки) не хранятся, а рассчитываются в представлениях "
        "обзора происшествий, загрузки зон и сроков проверки оборудования, что исключает "
        "аномалию обновления;",
        "история обработки вынесена в журнал событий (связь один ко многим), а периодические "
        "замеры и проверки - в таблицы посещаемости и проверок оборудования, что устраняет "
        "дублирование и позволяет хранить произвольное число событий.",
    ])
    add_paragraph(doc,
        "Отказ от денормализации осознан: при демонстрационном объёме (64 "
        "происшествия, 1080 замеров) соединения выполняются быстро, а целостность "
        "и однозначность данных важнее экономии нескольких миллисекунд.")

    h2(doc, "2.3 Словарь данных")
    add_paragraph(doc,
        "Словарь данных описывает назначение полей, типы и ограничения. Типы "
        "указаны в терминах SQLite: TEXT для строк и дат в формате ISO "
        "(yyyy-MM-dd HH:mm:ss), INTEGER для целых и логических значений (0/1), "
        "REAL для площади.")

    dictionary = [
        ("Таблица 4 — positions (должности)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор должности"],
            ["code", "TEXT", "NOT NULL, UNIQUE, 2–20 символов", "Код должности"],
            ["title", "TEXT", "NOT NULL, UNIQUE, 3–80 символов", "Наименование"],
            ["can_manage", "INTEGER", "NOT NULL, 0/1", "Признак руководящей должности"],
        ]),
        ("Таблица 5 — staff (сотрудники)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор сотрудника"],
            ["full_name", "TEXT", "NOT NULL, 5–120 символов", "ФИО"],
            ["position_id", "INTEGER", "FK → positions, RESTRICT", "Должность"],
            ["phone", "TEXT", "NOT NULL, UNIQUE, шаблон +7XXXXXXXXXX", "Телефон"],
            ["hired_at", "TEXT", "NOT NULL, корректная дата", "Дата приёма"],
            ["is_active", "INTEGER", "NOT NULL, 0/1", "Признак активности"],
        ]),
        ("Таблица 6 — zones (зоны аквапарка)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор зоны"],
            ["name", "TEXT", "NOT NULL, UNIQUE, 3–60 символов", "Название"],
            ["zone_type", "TEXT", "NOT NULL, pool/slide/hall/spa/kids", "Тип зоны"],
            ["capacity", "INTEGER", "NOT NULL, 1–500", "Вместимость, чел."],
            ["area_m2", "REAL", "NOT NULL, > 0", "Площадь, м²"],
            ["status", "TEXT", "NOT NULL, open / closed / maintenance", "Статус"],
            ["opened_at", "TEXT", "NOT NULL, корректная дата", "Дата открытия"],
        ]),
        ("Таблица 7 — equipment (оборудование)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор"],
            ["code", "TEXT", "NOT NULL, UNIQUE, шаблон CAM/PMP/SNS/LGT-XXX", "Код"],
            ["zone_id", "INTEGER", "FK → zones, RESTRICT", "Зона размещения"],
            ["kind", "TEXT", "NOT NULL, camera/pump/sensor/lighting", "Вид"],
            ["installed_at", "TEXT", "NOT NULL, корректная дата", "Дата установки"],
            ["status", "TEXT", "NOT NULL, active/faulty/maintenance/retired", "Состояние"],
        ]),
        ("Таблица 8 — shifts (смены)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор смены"],
            ["staff_id", "INTEGER", "FK → staff, RESTRICT", "Сотрудник"],
            ["zone_id", "INTEGER", "FK → zones, RESTRICT", "Зона"],
            ["starts_at", "TEXT", "NOT NULL, дата-время", "Начало"],
            ["ends_at", "TEXT", "NOT NULL, дата-время, > starts_at", "Окончание"],
            ["note", "TEXT", "NULL или до 200 символов", "Примечание"],
        ]),
        ("Таблица 9 — incident_types (типы происшествий)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор"],
            ["code", "TEXT", "NOT NULL, UNIQUE, 2–20 символов", "Код типа"],
            ["title", "TEXT", "NOT NULL, UNIQUE, 3–80 символов", "Название"],
            ["default_criticality", "INTEGER", "NOT NULL, 1–3", "Критичность по умолчанию"],
        ]),
        ("Таблица 10 — incidents (происшествия)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор"],
            ["zone_id", "INTEGER", "FK → zones, RESTRICT", "Зона"],
            ["type_id", "INTEGER", "FK → incident_types, RESTRICT", "Тип"],
            ["equipment_id", "INTEGER", "FK → equipment, SET NULL", "Оборудование"],
            ["criticality", "INTEGER", "NOT NULL, 1–3", "Критичность"],
            ["status", "TEXT", "NOT NULL, new / in_progress / resolved / closed", "Статус"],
            ["description", "TEXT", "NOT NULL, 5–500 символов", "Описание"],
            ["reported_by", "INTEGER", "FK → staff, RESTRICT", "Зарегистрировал"],
            ["opened_at", "TEXT", "NOT NULL, дата-время", "Момент регистрации"],
            ["resolved_at", "TEXT", "NULL для открытых; >= opened_at", "Момент решения"],
            ["resolution", "TEXT", "NULL или 5–500 символов", "Текст решения"],
        ]),
        ("Таблица 11 — incident_events (история)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор события"],
            ["incident_id", "INTEGER", "FK → incidents, RESTRICT", "Происшествие"],
            ["staff_id", "INTEGER", "FK → staff, RESTRICT", "Автор события"],
            ["action", "TEXT", "created / taken / resolved / closed / reopened / commented", "Действие"],
            ["comment", "TEXT", "NULL или до 300 символов", "Комментарий"],
            ["created_at", "TEXT", "NOT NULL, дата-время", "Момент события"],
        ]),
        ("Таблица 12 — attendance (посещаемость)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор замера"],
            ["zone_id", "INTEGER", "FK → zones, RESTRICT", "Зона"],
            ["measured_at", "TEXT", "NOT NULL, дата-время", "Момент замера"],
            ["visitors", "INTEGER", "NOT NULL, 0–500", "Посетителей"],
            ["source", "TEXT", "NOT NULL, camera/manual/turnstile", "Источник данных"],
        ]),
        ("Таблица 13 — equipment_checks (проверки)", [
            ["id", "INTEGER", "PK, AUTOINCREMENT", "Идентификатор проверки"],
            ["equipment_id", "INTEGER", "FK → equipment, RESTRICT", "Оборудование"],
            ["staff_id", "INTEGER", "FK → staff, RESTRICT", "Проверяющий"],
            ["checked_at", "TEXT", "NOT NULL, дата-время", "Момент проверки"],
            ["result", "TEXT", "NOT NULL, ok/warning/failed", "Результат"],
            ["comment", "TEXT", "NULL или до 300 символов", "Комментарий"],
        ]),
    ]
    for caption, rows in dictionary:
        table_title = caption.split("—", 1)[1].strip()
        number = CHAPTER["table"] + 1
        add_paragraph(doc,
            f"Структура таблицы {table_title} приведена в таблице "
            f"{CHAPTER['label']}.{number}.")
        add_table(doc, ["Поле", "Тип", "Ограничения", "Назначение"], rows,
                  widths=[3.4, 2.0, 7.0, 4.6], caption=caption, sizes=9)

    h2(doc, "2.4 Правила целостности и политика удаления")
    add_paragraph(doc,
        "Правила предметной области реализованы на двух уровнях: ограничениями "
        "схемы (PRIMARY KEY, FOREIGN KEY, UNIQUE, CHECK) и триггерами, которые "
        "проверяют логику, недоступную декларативным ограничениям. Основные "
        "правила приведены в таблице 2.11.")
    add_table(doc,
        ["ID", "Правило", "Реализация"],
        [
            ["П1", "Статус происшествия принимает одно из четырёх значений",
             "CHECK (status IN (...))"],
            ["П2", "Критичность — целое число от 1 до 3", "CHECK (criticality BETWEEN 1 AND 3)"],
            ["П3", "Допустимы переходы «новое - в работе - решено - закрыто» и "
             "«решено - в работе»", "Триггер trg_incident_status_transition"],
            ["П4", "Зона, тип, время регистрации и автор происшествия неизменяемы",
             "Триггер trg_incident_immutable_facts"],
            ["П5", "Происшествия не удаляются", "Триггер trg_incident_delete_forbidden"],
            ["П6", "Смены одного сотрудника не пересекаются по времени",
             "Триггеры trg_shift_no_overlap_insert/update"],
            ["П7", "Смена назначается только активному сотруднику",
             "Триггер trg_shift_active_staff"],
            ["П8", "Удалять можно только ещё не начавшиеся смены",
             "Триггер trg_shift_delete_future_only"],
            ["П9", "Нельзя удалить зону, сотрудника или оборудование, на которые "
             "ссылаются операции", "FOREIGN KEY ... ON DELETE RESTRICT"],
            ["П10", "Телефон, название зоны, код оборудования и замер в одну "
             "минуту уникальны", "UNIQUE-ограничения"],
            ["П11", "Решение закрытого происшествия неизменяемо",
             "Триггер trg_incident_closed_immutable"],
            ["П12", "Журнал событий доступен только для добавления",
             "Триггеры trg_incident_events_immutable/delete_forbidden"],
            ["П13", "Оборудование относится к зоне происшествия",
             "Триггеры trg_incident_equipment_zone_insert/update"],
        ],
        widths=[1.3, 8.4, 7.3], caption="Таблица 14 — Правила целостности",
        sizes=9)
    add_paragraph(doc,
        "Политика удаления построена по принципу сохранения истории. Справочники "
        "и операции связаны внешними ключами с режимом RESTRICT: удаление зоны, "
        "сотрудника или типа, которые уже использованы, отклоняется СУБД. "
        "Происшествия защищены отдельным триггером и не удаляются никогда. "
        "Оборудование при удалении обнуляет ссылку в происшествии, но сама запись "
        "происшествия остаётся. Смены можно удалять только до их начала; "
        "прошедшие смены остаются в истории.")
    add_paragraph(doc,
        "Такая политика осознанно ограничивает пользователя: вместо удаления "
        "ошибочной зоны он может перевести её в состояние «закрыта» или "
        "«на обслуживании». Это соответствует требованиям надзорных органов и позволяет восстановить "
        "хронологию событий.")

    h2(doc, "2.5 Индексы и представления")
    add_paragraph(doc,
        "Для ускорения типовых запросов создано шесть индексов. Они покрывают "
        "фильтрацию происшествий по статусу и времени, выборку по зоне за период, "
        "ленту событий, замеры посещаемости, проверки оборудования и поиск "
        "пересечений смен. Перечень индексов приведён в таблице 2.12.")
    add_table(doc,
        ["Индекс", "Поля", "Назначение"],
        [
            ["idx_incidents_status_opened", "incidents(status, opened_at)",
             "Оперативный отчёт и список открытых происшествий"],
            ["idx_incidents_zone_opened", "incidents(zone_id, opened_at)",
             "Карточка зоны и сводный отчёт"],
            ["idx_events_incident_time", "incident_events(incident_id, created_at)",
             "История происшествия"],
            ["idx_attendance_zone_time", "attendance(zone_id, measured_at)",
             "Последний замер и пик посещаемости"],
            ["idx_checks_equipment_time", "equipment_checks(equipment_id, checked_at)",
             "Последняя проверка оборудования"],
            ["idx_shifts_staff_start", "shifts(staff_id, starts_at)",
             "Расписание и проверка пересечений"],
        ],
        widths=[5.2, 5.6, 6.2], caption="Таблица 15 — Индексы базы данных",
        sizes=9)
    add_paragraph(doc,
        "Обоснование индекса по статусу и времени открытия происшествий проверено "
        "с помощью команды EXPLAIN. Для запроса Q13 «открытые происшествия с "
        "расшифровкой справочников» план показывает поиск по индексу, то есть СУБД "
        "не сканирует всю таблицу, а отбирает строки по статусу. Остальные таблицы "
        "подключаются по первичным ключам. Команда и фрагмент запроса приведены "
        "ниже:")
    add_code(doc, """EXPLAIN QUERY PLAN
SELECT ... FROM incidents i
JOIN zones z ON z.id = i.zone_id
WHERE i.status IN ('new', 'in_progress')
ORDER BY i.opened_at;

-- Фрагмент плана:
-- SEARCH i USING INDEX idx_incidents_status_opened (status=?)
-- SEARCH z USING INTEGER PRIMARY KEY (rowid=?)
-- USE TEMP B-TREE FOR ORDER BY""")
    add_paragraph(doc,
        "Созданы три представления. Представление обзора происшествий объединяет происшествие "
        "со справочниками и вычисляет длительность; v_zone_load возвращает "
        "последний замер посещаемости и процент загрузки; v_equipment_due "
        "показывает дату последней проверки и число дней просрочки. "
        "Представления упрощают запросы приложения и исключают дублирование "
        "формул в коде.")

    h2(doc, "2.6 Модель жизненного цикла происшествия")
    add_paragraph(doc,
        "Статусная модель является конечным автоматом с одним обратимым "
        "переходом. Переход в состояние «закрыто» необратим: закрытое происшествие "
        "остаётся в истории и не может быть возвращено в работу. Такое решение "
        "защищает отчётность от ретроспективных изменений. Жизненный цикл "
        "происшествия показан на рисунке 2.3.")
    add_figure(doc, DIAG / "status.png", "Рисунок 3 — Жизненный цикл происшествия", 15.0)
    add_paragraph(doc,
        "Каждый переход выполняется в транзакции: обновляется строка происшествия и "
        "добавляется событие в журнал событий с автором, действием и "
        "комментарием. Если триггер отклоняет переход, транзакция откатывается, и "
        "в истории не остаётся частичных данных.")
    add_paragraph(doc,
        "Допустимые переходы, соответствующие им события и условия приведены в "
        "таблице 2.13. Любая другая комбинация статусов отклоняется триггером.")
    add_table(doc,
        ["Текущий статус", "Событие", "Новый статус", "Условие"],
        [
            ["Новое", "Взятие в работу", "В работе", "Назначен ответственный"],
            ["В работе", "Решение", "Решено", "Указаны решение и время решения"],
            ["Решено", "Закрытие", "Закрыто", "Старший администратор подтвердил решение"],
            ["Решено", "Возврат", "В работе", "Работа возобновлена, решение отменено"],
            ["Закрыто", "Любое изменение", "Не допускается", "Триггер отклоняет операцию"],
        ],
        widths=[3.6, 3.6, 3.6, 6.6],
        caption="Таблица 13 - Допустимые переходы статусов происшествия",
        sizes=9, center_cols={0, 2})
    add_paragraph(doc,
        "Ограниченный набор переходов снижает риск ошибочных состояний. "
        "Например, происшествие нельзя закрыть, минуя стадию решения, а "
        "закрытую запись нельзя вернуть в работу без создания новой. Если "
        "решение оказалось неверным, ответственный возвращает происшествие в "
        "работу, и в журнале сохраняются оба события с авторами и временем.")
    add_paragraph(doc,
        "История событий позволяет восстановить последовательность действий и "
        "объяснить, почему происшествие находится в текущем состоянии. Для "
        "каждого перехода записываются автор, действие, комментарий и метка "
        "времени. Поэтому отчётность опирается не только на итоговый статус, но "
        "и на полную хронологию обработки, что важно при разборе инцидентов и "
        "проверке качества работы смены.")
    add_paragraph(doc,
        "Модель используется и в интерфейсе: карточка происшествия показывает "
        "только те действия, которые допустимы для текущего состояния. "
        "Согласованность модели и реализации подтверждена автоматическими "
        "тестами переходов.")


# ---------------------------------------------------------------------------
#  Раздел 3
# ---------------------------------------------------------------------------

def chapter_sql(doc: Document) -> None:
    h1(doc, "3 SQL-реализация базы данных")

    h2(doc, "3.1 Состав SQL-скриптов")
    add_paragraph(doc,
        "База данных создаётся и наполняется набором независимых скриптов. "
        "Разделение схемы и данных позволяет пересоздать структуру без потери "
        "генератора демонстрационного наполнения, а также использовать разные "
        "наборы данных для разработки и демонстрации. Состав SQL-скриптов "
        "приведён в таблице 3.1.")
    add_table(doc,
        ["Файл", "Назначение", "Объём"],
        [
            ["db/01_schema.sql", "DDL: таблицы, ограничения, триггеры, индексы, "
             "представления", "10 таблиц, 13 триггеров, 6 индексов, 3 представления"],
            ["db/02_seed.sql", "Демонстрационное наполнение (генерируется "
             "tools/generate_seed.py)", "64 происшествия, 186 событий, 270 смен, "
             "1080 замеров, 48 проверок"],
            ["db/03_queries.sql", "13 запросов по категориям задания и EXPLAIN",
             "Q01–Q13"],
            ["db/04_reports.sql", "SQL трёх отчётов", "R01–R03"],
            ["db/05_demo_operations.sql", "Демонстрационные операции и транзакции",
             "вставка, изменение, удаление, откат"],
            ["tools/build_db.py", "Сборка файла базы и копии во встроенные ресурсы",
             "проверка целостности и внешних ключей"],
        ],
        widths=[5.0, 7.4, 4.6], caption="Таблица 16 — Состав SQL-скриптов",
        sizes=9)

    h2(doc, "3.2 Создание схемы")
    add_paragraph(doc,
        "Скрипт 01_schema.sql создаёт таблицы в порядке, обеспечивающем "
        "разрешимость внешних ключей: сначала справочники должностей, "
        "затем независимые сущности (зоны и сотрудники), затем "
        "зависящие от них оборудование и смены, после - происшествия и подчинённые "
        "таблицы. Для всех внешних ключей явно указаны действия ON DELETE и "
        "ON UPDATE. Например, для оборудования в происшествии выбрано "
        "ON DELETE SET NULL, для остальных — RESTRICT.")
    add_paragraph(doc,
        "Ограничения CHECK проверяют не только диапазоны, но и форматы: телефон "
        "соответствует шаблону +7XXXXXXXXXX, код оборудования — одному из четырёх "
        "префиксов, даты преобразуются функцией date()/datetime(). Для "
        "согласованности статуса и полей решения используется табличное "
        "CHECK-ограничение: открытое происшествие не может иметь времени и "
        "текста решения, а решённое или закрытое - обязано их иметь. Фрагмент "
        "определения таблицы происшествий приведён ниже:")
    add_code(doc, """CREATE TABLE incidents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    zone_id      INTEGER NOT NULL REFERENCES zones (id) ON DELETE RESTRICT,
    type_id      INTEGER NOT NULL REFERENCES incident_types (id) ON DELETE RESTRICT,
    equipment_id INTEGER REFERENCES equipment (id) ON DELETE SET NULL,
    criticality  INTEGER NOT NULL CHECK (criticality BETWEEN 1 AND 3),
    status       TEXT NOT NULL DEFAULT 'new'
                 CHECK (status IN ('new', 'in_progress', 'resolved', 'closed')),
    description  TEXT NOT NULL
                 CHECK (length(trim(description)) BETWEEN 5 AND 500),
    reported_by  INTEGER NOT NULL REFERENCES staff (id) ON DELETE RESTRICT,
    opened_at    TEXT NOT NULL CHECK (datetime(opened_at) IS NOT NULL),
    resolved_at  TEXT,
    resolution   TEXT CHECK (resolution IS NULL
                 OR length(trim(resolution)) BETWEEN 5 AND 500),
    CHECK ((status IN ('resolved', 'closed') AND resolved_at IS NOT NULL
            AND resolution IS NOT NULL)
        OR (status IN ('new', 'in_progress') AND resolved_at IS NULL
            AND resolution IS NULL))
);""")

    h2(doc, "3.3 Демонстрационное наполнение")
    add_paragraph(doc,
        "Наполнение формируется детерминированным генератором с фиксированным "
        "seed. Даты рассчитываются относительно текущего момента, поэтому "
        "оперативный и сводный отчёты всегда содержательны независимо от даты "
        "запуска. Генератор распределяет статусы (10 новых, 12 в работе, 16 "
        "решённых, 26 закрытых), создаёт для каждого происшествия согласованную "
        "историю событий и подбирает тип происшествия, соответствующий типу зоны: "
        "в холле не появляется «человек в воде», а на горке — «скользкий пол у "
        "раздевалок».")
    add_paragraph(doc,
        "Зона 8 «Пальмы» намеренно оставлена без происшествий. Это позволяет "
        "продемонстрировать запрос Q09 с NOT EXISTS, который находит зоны без "
        "зарегистрированных происшествий за период, и проверить, что отчёт "
        "корректно показывает такие зоны. Замеры посещаемости генерируются за 45 "
        "дней по три раза в сутки, проверки оборудования — за 60 дней, включая "
        "просроченные, чтобы проблемный отчёт не был пустым. Объём "
        "демонстрационных данных приведён в таблице 3.2.")
    add_table(doc,
        ["Таблица", "Строк", "Комментарий"],
        [
            ["positions (должности)", "6", "Администратор, старший администратор, спасатель, "
             "оператор, техник, кассир"],
            ["staff (сотрудники)", "16", "15 активных, 1 неактивный спасатель"],
            ["zones (зоны)", "8", "2 бассейна, 2 горки, СПА, холл, детская зона, зона отдыха"],
            ["equipment (оборудование)", "16", "Камеры, насосы, датчики, освещение"],
            ["shifts (смены)", "270", "Прошлые 10 дней и будущие 7 дней"],
            ["incident_types (типы происшествий)", "8", "Падение, вода, скопление, пол, оборудование, "
             "правила, потеря ребёнка, медпомощь"],
            ["incidents (происшествия)", "64", "Основная операционная таблица"],
            ["incident_events (события)", "186", "Полная история обработки"],
            ["attendance (посещаемость)", "1080", "45 дней × 8 зон × 3 замера"],
            ["equipment_checks (проверки)", "48", "Проверки за 60 дней"],
        ],
        widths=[4.2, 2.0, 10.8], caption="Таблица 17 — Объём демонстрационных данных",
        sizes=9, center_cols={1})

    h2(doc, "3.4 Триггеры")
    add_paragraph(doc,
        "Тринадцать триггеров реализуют правила П3-П13. Триггер статуса "
        "сравнивает старое и новое значения статуса и разрешает только четыре "
        "перехода; остальные прерывают операцию командой прерывания. Триггер "
        "неизменяемости запрещает менять зону, тип, время регистрации и автора. "
        "Отдельный триггер запрещает удаление происшествия. Два триггера "
        "проверяют пересечение смен при вставке и обновлении, триггеры "
        "активности сотрудника действуют при вставке и обновлении смены, ещё "
        "один триггер разрешает удалять только будущие смены. Триггер "
        "trg_incident_closed_immutable запрещает изменять решение закрытого "
        "происшествия, два триггера защищают журнал incident_events от "
        "изменения и удаления, два триггера проверяют принадлежность "
        "оборудования зоне происшествия при вставке и обновлении. Устройство "
        "триггера, проверяющего допустимость перехода статуса, показано ниже:")
    add_code(doc, """CREATE TRIGGER trg_incident_status_transition
BEFORE UPDATE OF status ON incidents
WHEN NOT (
    (OLD.status = 'new' AND
     NEW.status = 'in_progress')
 OR (OLD.status = 'in_progress' AND
     NEW.status = 'resolved')
 OR (OLD.status = 'resolved' AND
     NEW.status = 'closed')
 OR (OLD.status = 'resolved' AND
     NEW.status = 'in_progress')
)
BEGIN
    SELECT RAISE(ABORT, 'invalid_status_transition');
END;""")
    add_paragraph(doc,
        "Триггеры не дублируют проверки приложения, а являются последним "
        "рубежом целостности. Даже при прямом изменении базы через SQLite "
        "недопустимое действие будет отклонено. Текстовые коды ошибок "
        "преобразуются приложением в понятные пользователю сообщения.")

    h2(doc, "3.5 Транзакции")
    add_paragraph(doc,
        "Все операции, изменяющие несколько таблиц, выполняются в транзакции. "
        "При регистрации происшествия одной транзакцией создаются запись о "
        "происшествии и событие создания в журнале событий. При смене статуса "
        "обновляется происшествие и добавляется событие о взятии в работу, "
        "решении, закрытии или возврате. Если любой шаг завершается ошибкой "
        "(например, триггер запретил переход), выполняется откат, и база "
        "остаётся в исходном состоянии. Это проверено тестами T01-T03. Фрагмент "
        "транзакции регистрации происшествия приведён ниже:")
    add_code(doc, """db.beginTransaction()
try {
    val id = db.insertOrThrow("incidents", null, values)
    db.insertOrThrow("incident_events", null, eventValues(id, "created"))
    db.setTransactionSuccessful()
} finally {
    db.endTransaction()   // откат при исключении
}""")

    h2(doc, "3.6 Запросы по категориям задания")
    add_paragraph(doc,
        "В файле 03_queries.sql собраны тринадцать запросов, покрывающих все "
        "категории методических указаний. Каждый запрос параметризован и "
        "сопровождается комментарием с назначением и местом использования. "
        "Запросы сгруппированы по возрастанию сложности: от выборки с условиями "
        "и сортировкой до соединений, агрегирования, обобщённых табличных "
        "выражений и поиска отсутствующих связей.")
    add_paragraph(doc,
        "Отдельные запросы изменяют данные и демонстрируют insert, update и "
        "delete с проверкой ограничений. Запрос с представлением и индексом "
        "показывает, как СУБД использует созданные объекты. Состав запросов и "
        "места их применения в приложении приведены в таблице 3.3.")
    add_table(doc,
        ["ID", "Категория", "Содержание", "Где используется"],
        [
            ["Q01", "Выборка с условиями и сортировкой (1/2)",
             "Происшествия за период с фильтром по статусу", "Экран «Происшествия»"],
            ["Q02", "Выборка с условиями и сортировкой (2/2)",
             "Поиск зон по названию и типу, сортировка по загрузке", "Экран «Зоны»"],
            ["Q03", "Соединение таблиц (1/3)",
             "Происшествия с зоной, типом и автором", "Сводный отчёт, CSV"],
            ["Q04", "Соединение таблиц (2/3)",
             "График смен с должностями и зонами", "Экран «Смены»"],
            ["Q05", "Соединение таблиц (3/3, 4 таблицы)",
             "Оборудование, зона, последняя проверка, проверяющий",
             "Проблемный отчёт"],
            ["Q06", "Агрегирование с GROUP BY и HAVING (1/2)",
             "Сводка происшествий по зонам с минимальным числом", "Сводный отчёт"],
            ["Q07", "Агрегирование с GROUP BY и HAVING (2/2)",
             "Пиковая и средняя посещаемость по зонам и дням", "Отчёт посещаемости"],
            ["Q08", "CTE / подзапрос", "Нагрузка сотрудников по обработке "
             "происшествий", "Сводный отчёт"],
            ["Q09", "NOT EXISTS", "Зоны без происшествий за период", "Проблемный отчёт"],
            ["Q10", "INSERT", "Регистрация происшествия", "Экран регистрации"],
            ["Q11", "UPDATE", "Перевод статуса и фиксация решения", "Карточка"],
            ["Q12", "DELETE", "Отмена будущей смены", "Экран «Смены»"],
            ["Q13", "Представление + индекс + EXPLAIN", "Открытые происшествия "
             "через представление обзора происшествий", "Оперативный отчёт"],
        ],
        widths=[1.2, 5.0, 7.2, 3.6], caption="Таблица 18 — SQL-запросы",
        sizes=8.8)

    h2(doc, "3.7 Отчёты")
    add_paragraph(doc,
        "Три отчёта реализованы отдельными SQL-запросами и вызываются из "
        "приложения с параметрами. Оперативный отчёт показывает незавершённые "
        "происшествия, отсортированные по критичности и времени открытия; в нём "
        "есть ответственный, назначенный при взятии в работу, и возраст "
        "происшествия в минутах. Сводный отчёт агрегирует данные по зонам за "
        "период: общее число происшествий, решённые и открытые, среднее время "
        "решения, пик посещаемости. Проблемный отчёт объединяет три источника "
        "проблем: перегрузку зон, открытые происшествия старше порога и проверки "
        "оборудования старше 30 дней. Состав отчётов приведён в таблице 3.4.")
    add_table(doc,
        ["Отчёт", "Параметры", "Колонки", "Особенность"],
        [
            ["Оперативный (R01)", "минимальная критичность", "№, открыто, зона, "
             "тип, критичность, статус, ответственный, возраст",
             "Сортировка по критичности и возрасту"],
            ["Сводный (R02)", "начало и конец периода", "зона, всего, решено, "
             "открыто, среднее решение, пик посетителей",
             "LEFT JOIN сохраняет зоны без происшествий"],
            ["Проблемный (R03)", "порог просрочки, мин", "тип проблемы, объект, "
             "детали, показатель", "UNION ALL трёх категорий проблем"],
        ],
        widths=[3.4, 3.4, 6.6, 3.6], caption="Таблица 19 — Отчёты",
        sizes=9)
    add_paragraph(doc,
        "Любой отчёт выгружается в CSV. Файл формируется в кэше приложения, "
        "содержит BOM UTF-8 для корректного открытия в Excel, разделитель «;» и "
        "экранирование кавычек. Передача файла другим приложениям выполняется "
        "через системный механизм обмена, что не требует разрешений на внешнее хранилище.")

    h2(doc, "3.8 Параметризация запросов")
    add_paragraph(doc,
        "Приложение не конкатенирует пользовательские значения в SQL. Все "
        "параметры передаются через массив аргументов запроса или через "
        "набор значений, что исключает SQL-инъекции. Для поиска по шаблону "
        "специальные символы %, _ и обратная косая черта экранируются, а в "
        "запросе указан ESCAPE. Числовые параметры в выражениях без колонной "
        "аффинности приводятся функцией CAST, чтобы сравнение не зависело от "
        "типа переданной строки.")


# ---------------------------------------------------------------------------
#  Раздел 4
# ---------------------------------------------------------------------------

def chapter_app(doc: Document) -> None:
    h1(doc, "4 Реализация мобильного приложения")

    h2(doc, "4.1 Архитектура приложения")
    add_paragraph(doc,
        "Приложение построено по слоистой архитектуре. Слой представления "
        "образован экранами Jetpack Compose и моделями представления с потоком состояния. "
        "Слой приложения содержит репозиторий, который выполняет "
        "параметризованные SQL-запросы, управляет транзакциями и преобразует "
        "ошибки СУБД в понятные сообщения. Слой хранения представлен "
        "менеджером базы данных, который копирует готовую базу из встроенных ресурсов при первом "
        "запуске, открывает её и обеспечивает сброс к демонстрационному "
        "состоянию. Архитектура приложения показана на рисунке 4.1.")
    add_figure(doc, DIAG / "architecture.png", "Рисунок 4 — Архитектура приложения", 16.5)
    add_paragraph(doc,
        "Использование объектно-реляционного отображения не применялось осознанно: целью курсового проекта "
        "является демонстрация владения SQL. Все запросы написаны вручную, "
        "прочитаны через курсор и преобразованы в неизменяемые классы данных "
        "Kotlin. Это делает поведение приложения прозрачным и позволяет "
        "показать в пояснительной записке реальные SQL-конструкции.")

    h2(doc, "4.2 Стек технологий и структура проекта")
    add_paragraph(doc,
        "Технологический стек проекта и назначение компонентов приведены "
        "в таблице 4.1.")
    add_table(doc,
        ["Компонент", "Версия / решение", "Назначение"],
        [
            ["Язык", "Kotlin 2.0.21", "Разработка приложения"],
            ["Интерфейс", "Jetpack Compose, Material 3 (BOM 2024.09.03)",
             "Декларативный интерфейс"],
            ["Навигация", "Navigation Compose 2.8.2", "Переходы между экранами"],
            ["Состояние", "Модель представления и поток состояния", "Асинхронная загрузка данных"],
            ["СУБД", "SQLite (встроенная библиотека Android)", "Локальное хранение"],
            ["Сборка", "Gradle 8.7, JDK 17", "Сборка APK"],
            ["Версии платформы", "26 / 34", "Android 8.0 и выше"],
            ["Тесты", "JUnit 4, Robolectric 4.13, нативный SQLite",
             "25 автоматических тестов приложения"],
        ],
        widths=[4.0, 7.0, 6.0], caption="Таблица 20 — Технологический стек",
        sizes=9)
    add_paragraph(doc,
        "Исходный код разделён на пакеты данных (менеджер базы, "
        "репозиторий, модели, экспорт CSV), моделей представления, "
        "экранов (девять экранов), общих компонентов, "
        "темы оформления и утилит форматирования дат и статусов. "
        "Такое разделение упрощает навигацию по проекту и повторное использование "
        "компонентов.")

    h2(doc, "4.3 Экраны приложения")
    add_paragraph(doc,
        "Интерфейс состоит из главного экрана, журнала происшествий, карточки "
        "происшествия, формы регистрации, экранов зон, смен, отчётов, "
        "настроек и справочников сотрудников и оборудования. Нижняя панель "
        "навигации содержит пять основных разделов; "
        "карточка и форма открываются поверх неё. Все экраны поддерживают "
        "светлую и тёмную тему, используют крупные элементы и понятные подписи.")

    h3(doc, "Главный экран")
    add_paragraph(doc,
        "Главный экран показывает дату, имя администратора и четыре "
        "показателя: открытые происшествия, происшествия высокой критичности, "
        "перегруженные зоны и просроченные проверки. Ниже выводятся последние "
        "происшествия и кнопки быстрых действий. Данные обновляются при "
        "возврате на экран и по кнопке обновления. Если база недоступна, "
        "показывается карточка ошибки с возможностью повторить запрос. Главный "
        "экран показан на рисунке 4.2.")
    add_figure(doc, SHOTS / "01_dashboard.png", "Рисунок 5 — Главный экран", 6.4)

    h3(doc, "Журнал происшествий")
    add_paragraph(doc,
        "Журнал поддерживает поиск по зоне, типу и описанию, фильтры по статусу "
        "и минимальной критичности, сортировку по дате, критичности и "
        "длительности. Каждая карточка содержит цветовую полосу критичности, "
        "статус, тип, описание, время и длительность. Пустой результат "
        "сопровождается подсказкой изменить условия поиска. Журнал происшествий "
        "показан на рисунке 4.3.")
    add_figure(doc, SHOTS / "02_incidents.png", "Рисунок 6 — Журнал происшествий", 6.4)

    h3(doc, "Карточка происшествия")
    add_paragraph(doc,
        "Карточка объединяет реквизиты происшествия, описание, решение и "
        "хронологию событий. Визуальный индикатор показывает пройденные статусы. "
        "Доступные действия зависят от текущего статуса: взять в работу, "
        "зафиксировать решение, закрыть, вернуть в работу. Закрытое происшествие "
        "не предлагает действий и поясняет, что запись хранится в истории. "
        "Карточка происшествия показана на рисунке 4.4.")
    add_figure(doc, SHOTS / "03_incident_detail.png", "Рисунок 7 — Карточка происшествия", 6.4)

    h3(doc, "Регистрация происшествия")
    add_paragraph(doc,
        "Форма содержит выбор зоны и типа из справочников, необязательный выбор "
        "оборудования, критичность 1–3 и описание. При выборе типа критичность "
        "подставляется по умолчанию. Кнопка сохранения блокируется на время "
        "записи; ошибки валидации показываются над формой. Регистрация "
        "выполняется одной транзакцией. Форма регистрации показана на "
        "рисунке 4.5.")
    add_figure(doc, SHOTS / "04_create_incident.png", "Рисунок 8 — Форма регистрации", 6.4)

    h3(doc, "Зоны аквапарка")
    add_paragraph(doc,
        "Экран зон показывает название, тип, площадь, вместимость, текущее число "
        "посетителей и процент загрузки. Цвет индикатора меняется при загрузке "
        "выше 80 % и выше 100 %. Администратор может изменить вместимость и "
        "статус, добавить зону или удалить её. Удаление зоны с связанными "
        "записями отклоняется базой, о чём приложение сообщает пользователю. "
        "Экран зон показан на рисунке 4.6.")
    add_figure(doc, SHOTS / "05_zones.png", "Рисунок 9 — Зоны аквапарка", 6.4)

    h3(doc, "Смены сотрудников")
    add_paragraph(doc,
        "Смены отображаются по дням недели с переключением периода. При "
        "назначении выбираются сотрудник, зона, дата, время начала и "
        "длительность. База данных проверяет пересечение смен и активность "
        "сотрудника. Удалить можно только будущую смену; прошедшие смены "
        "помечены и защищены от удаления. Экран смен показан на рисунке 4.7.")
    add_figure(doc, SHOTS / "06_shifts.png", "Рисунок 10 — Смены сотрудников", 6.4)

    h3(doc, "Отчёты")
    add_paragraph(doc,
        "Экран отчётов содержит три вкладки. Оперативный отчёт фильтруется по "
        "минимальной критичности; сводный — по периоду с быстрыми кнопками 7, 30 "
        "и 90 дней; проблемный — по порогу просрочки происшествия. Отчёт "
        "прокручивается, показывает число строк и пустое состояние, если данных "
        "нет. Кнопка в верхней панели выгружает CSV и открывает системное окно "
        "отправки файла. Оперативный отчёт показан на рисунке 4.8, проблемный "
        "отчёт - на рисунке 4.9.")
    add_figure(doc, SHOTS / "07_report_operational.png",
               "Рисунок 11 — Оперативный отчёт", 6.4)
    add_figure(doc, SHOTS / "09_report_problems.png",
               "Рисунок 12 — Проблемный отчёт", 6.4)

    h3(doc, "Настройки")
    add_paragraph(doc,
        "Экран настроек показывает путь к файлу базы, размер, версию схемы, "
        "количество происшествий и событий, а также число строк в каждой "
        "таблице. Здесь же можно восстановить демонстрационные данные. Действие "
        "требует подтверждения и заменяет текущую базу исходным набором. Экран "
        "настроек показан на рисунке 4.10.")
    add_figure(doc, SHOTS / "10_settings.png", "Рисунок 13 — Настройки", 6.4)

    h3(doc, "Сотрудники и оборудование")
    add_paragraph(doc,
        "Экран «Сотрудники и оборудование» открывается из раздела настроек и "
        "содержит две вкладки. На вкладке сотрудников отображаются ФИО, "
        "должность, телефон, дата приёма и признак активности; доступны "
        "добавление и редактирование записей с проверкой формата телефона и "
        "даты. На вкладке оборудования отображаются код, вид, зона, дата "
        "установки и состояние; предусмотрены добавление и изменение "
        "оборудования. Все изменения сохраняются в локальной базе SQLite и "
        "контролируются ограничениями схемы.")

    h2(doc, "4.4 Валидация форм")
    add_paragraph(doc,
        "Валидация выполняется на трёх уровнях: в интерфейсе (обязательность, "
        "длина, диапазоны), в репозитории (бизнес-проверки, например "
        "длительность смены) и в базе данных (CHECK, UNIQUE, FOREIGN KEY, "
        "триггеры). Даже при обходе интерфейса некорректные данные не попадут в "
        "базу. Проверяемые правила валидации приведены в таблице 4.2.")
    add_table(doc,
        ["Поле / действие", "Правило", "Сообщение"],
        [
            ["Зона происшествия", "обязательный выбор", "Выберите зону."],
            ["Тип происшествия", "обязательный выбор", "Выберите тип происшествия."],
            ["Описание", "5–500 символов", "Опишите происшествие (не менее 5 символов)."],
            ["Критичность", "1–3", "Недопустимое значение критичности."],
            ["Вместимость зоны", "1–500", "Вместимость зоны должна быть от 1 до 500."],
            ["Площадь зоны", "> 0", "Площадь должна быть положительной."],
            ["Смена", "начало < окончания, 1–12 ч", "Проверьте дату и время смены."],
            ["Пересечение смен", "интервалы не пересекаются",
             "У сотрудника уже есть смена, пересекающаяся по времени."],
            ["Неактивный сотрудник", "is_active = 1",
             "Нельзя назначить смену неактивному сотруднику."],
            ["Удаление прошедшей смены", "запрещено",
             "Прошедшую смену удалять нельзя: она хранится в истории."],
            ["Период отчёта", "начало ≤ конец", "Проверьте границы периода."],
            ["Порог отчёта", "15–1440 минут", "Порог вне допустимого диапазона."],
            ["Сотрудник", "ФИО 5–120, телефон +7XXXXXXXXXX",
             "Проверьте ФИО и телефон."],
            ["Оборудование", "код CAM/PMP/SNS/LGT-XXX, дата установки",
             "Проверьте код и дату установки."],
        ],
        widths=[5.4, 5.4, 6.2], caption="Таблица 21 — Валидация данных",
        sizes=9)

    h2(doc, "4.5 Обработка ошибок и пустые состояния")
    add_paragraph(doc,
        "Репозиторий перехватывает исключения СУБД и сопоставляет технические "
        "коды триггеров с сообщениями на русском языке. Экраны показывают эти "
        "сообщения в снекбаре или карточке ошибки; для ошибок чтения "
        "предусмотрена кнопка «Повторить». Пустые выборки не выглядят как "
        "сбой: для них создан компонент пустого состояния с пояснением. "
        "Сообщения об ошибках приведены в таблице 4.3.")
    add_table(doc,
        ["Технический код / условие", "Сообщение пользователю"],
        [
            ["shift_overlap", "У сотрудника уже есть смена, пересекающаяся по времени."],
            ["staff_is_inactive", "Нельзя назначить смену неактивному сотруднику."],
            ["shift_delete_forbidden", "Прошедшую смену удалять нельзя: она хранится в истории."],
            ["invalid_status_transition", "Недопустимый переход статуса происшествия."],
            ["incident_facts_are_immutable", "Зона, тип и время регистрации "
             "происшествия не изменяются."],
            ["incident_delete_forbidden", "Происшествия являются историческими "
             "данными и не удаляются."],
            ["incident_closed_immutable", "Решение закрытого происшествия "
             "изменить нельзя."],
            ["incident_events_immutable / delete_forbidden", "Журнал событий "
             "доступен только для добавления."],
            ["equipment_zone_mismatch", "Оборудование относится к другой зоне."],
            ["FOREIGN KEY", "Нельзя удалить запись: с ней связаны другие данные."],
            ["UNIQUE (zones.name)", "Зона с таким названием уже существует."],
            ["CHECK (capacity)", "Вместимость зоны должна быть от 1 до 500."],
        ],
        widths=[7.0, 10.0], caption="Таблица 22 — Сообщения об ошибках",
        sizes=9)

    h2(doc, "4.6 Сохранение данных между запусками")
    add_paragraph(doc,
        "При первом запуске менеджер базы данных копирует файл waterpark.db из встроенных ресурсов "
        "в приватный каталог приложения. Далее "
        "открывается обычная SQLiteDatabase в режиме чтения-записи, поэтому все "
        "изменения сохраняются на диске и переживают перезапуск приложения и "
        "устройства. Приложение не очищает базу при старте и не выполняет "
        "повторное копирование, если версия схемы совпадает. При обновлении "
        "APK и несовпадении PRAGMA user_version локальная демо-база "
        "автоматически заменяется актуальной копией из assets. Проверка "
        "восстановления после закрытия соединения включена в тест A12, а "
        "проверка добавления и изменения сотрудников и оборудования — в A16 и A17.")
    add_paragraph(doc,
        "Для возврата к исходному состоянию в настройках предусмотрена команда "
        "«Восстановить демо-данные». Она закрывает соединение, удаляет файл "
        "базы и журналы, повторно копирует встроенные ресурсы и открывает базу заново. "
        "Операция выполняется только по подтверждению пользователя.")

    h2(doc, "4.7 Экспорт CSV")
    add_paragraph(doc,
        "Модуль экспорта формирует файл report_ГГГГММДД_ЧЧММСС.csv в кэше "
        "приложения. В начале файла записываются заголовок отчёта, период и "
        "время формирования; затем строки таблицы. Кодировка UTF-8 с BOM, "
        "разделитель «;» — такие файлы корректно открываются в Excel с русской "
        "локалью. Значения, содержащие разделитель, кавычки или перевод строки, "
        "экранируются. Файл передаётся штатным механизмом обмена, что соответствует "
        "требованиям Android 7+ и не требует доступа ко внешнему хранилищу.")

    h2(doc, "4.8 Сборка и установка")
    add_paragraph(doc,
        "Проект собирается командой gradlew assembleDebug при установленных "
        "JDK 17 и Android SDK 34. Результат - app/build/outputs/apk/debug/"
        "app-debug.apk размером около 17 МБ. Для установки достаточно разрешить "
        "установку из неизвестных источников и открыть APK на устройстве. "
        "Основные команды сборки и установки приведены ниже:")
    add_code(doc, """set JAVA_HOME=C:\\Java\\jdk-17
set ANDROID_HOME=C:\\Android\\sdk
gradlew.bat assembleDebug
adb install -r app\\build\\outputs\\apk\\debug\\app-debug.apk""")
    add_paragraph(doc,
        "Сборка выполняется без подключения к сети, если зависимости уже "
        "загружены в локальный кэш Gradle. Готовый пакет устанавливается на "
        "устройство или эмулятор с Android 8.0 и выше. После установки приложение "
        "не требует дополнительных настроек: база данных создаётся из встроенных "
        "ресурсов при первом запуске, а все дальнейшие изменения сохраняются "
        "локально.")


# ---------------------------------------------------------------------------
#  Раздел 5
# ---------------------------------------------------------------------------

def chapter_testing(doc: Document) -> None:
    h1(doc, "5 Тестирование")

    h2(doc, "5.1 Методика и уровни тестирования")
    add_paragraph(doc,
        "Тестирование проведено на трёх уровнях. Первый уровень — проверки базы "
        "данных на языке Python: они работают с копией демонстрационной базы и "
        "проверяют ограничения, триггеры, транзакции, представления и "
        "целостность. Второй уровень — модульные тесты приложения на JUnit и "
        "Robolectric с нативной реализацией SQLite: они вызывают реальный "
        "репозиторий и проверяют SQL-запросы, транзакции и преобразование "
        "ошибок. Третий уровень - тесты интерфейса Robolectric с нативной графикой: "
        "они собирают экраны Compose, проверяют наличие ключевых элементов и "
        "сохраняют скриншоты.")
    add_paragraph(doc,
        "Все тесты воспроизводимы: база данных каждый раз создаётся заново из "
        "скриптов, а тестовые операции выполняются на копии, поэтому "
        "демонстрационные данные не изменяются. Общее число автоматических "
        "проверок базы и приложения — 49: 24 проверки базы, 17 тестов "
        "репозитория и 8 тестов интерфейса. Дополнительно 13 SQL-запросов "
        "проверяются отдельным скриптом. Уровни тестирования и состав проверок "
        "приведены в таблице 5.1.")
    add_table(doc,
        ["Уровень", "Инструменты", "Что проверяется", "Кол-во"],
        [
            ["База данных", "Python 3, sqlite3", "Ограничения, триггеры, "
             "транзакции и откат, представления, целостность", "24"],
            ["Репозиторий", "JUnit 4, Robolectric, нативный SQLite",
             "Запросы, фильтры, транзакции, ошибки, CSV, сохранность данных", "17"],
            ["Интерфейс", "Robolectric, нативная графика", "Сборка экранов, "
             "ключевые элементы, отсутствие падений", "8"],
        ],
        widths=[3.2, 4.6, 7.6, 1.6], caption="Таблица 23 — Уровни тестирования",
        sizes=9, center_cols={3})
    add_paragraph(doc,
        "Запуск всех проверок выполняется тремя командами: python "
        "tools\\test_database.py, gradlew.bat testDebugUnitTest и python "
        "tools\\run_queries.py. Протокол проверок базы сохраняется в файл "
        "docs/test_results.txt.")

    h2(doc, "5.2 Проверки базы данных")
    add_paragraph(doc,
        "Скрипт tools/test_database.py содержит двадцать четыре проверки. Каждая "
        "проверка фиксирует идентификатор, ожидаемый и фактический результат. "
        "Проверки охватывают успешную транзакцию, откат при недопустимом "
        "переходе, неизменяемость реквизитов, запрет удаления происшествия, "
        "пересечение смен, активность сотрудника, удаление прошедшей смены, "
        "уникальность и форматы полей, защиту журнала событий и решения "
        "закрытого происшествия, принадлежность оборудования зоне, локальное "
        "время и итоговую целостность базы.")
    add_paragraph(doc,
        "Каждая проверка выполняется независимо: перед запуском создаётся новая "
        "копия демонстрационной базы, затем выполняется одна операция и "
        "сравнивается ожидаемый результат с фактическим. Если операция должна "
        "завершиться ошибкой, проверяется не только сам факт отказа, но и код "
        "ошибки, а также отсутствие частично записанных строк. После проверки "
        "фиксируется идентификатор, описание, ожидаемое и полученное значения.")
    add_paragraph(doc,
        "Набор покрывает три группы правил: ограничения целостности, триггеры "
        "предметной области и транзакционную обработку. Отдельная проверка "
        "подтверждает, что демонстрационная база проходит проверку целостности и "
        "не содержит нарушений внешних ключей. Результаты приведены в таблице 5.2.")
    add_table(doc,
        ["ID", "Проверка", "Ожидаемый результат", "Итог"],
        [
            ["T01", "Решение происшествия с записью истории", "статус «решено», событие добавлено", "ПРОЙДЕН"],
            ["T02", "Откат транзакции при переходе «новое - закрыто»", "ошибка, событие не сохранено", "ПРОЙДЕН"],
            ["T03", "Откат при нарушении ограничения критичности", "ошибка, запись не создана", "ПРОЙДЕН"],
            ["T04", "Пересечение смен одного сотрудника", "код ошибки пересечения смен", "ПРОЙДЕН"],
            ["T05", "Удаление будущей смены", "успешно, строка удалена", "ПРОЙДЕН"],
            ["T06", "Удаление прошедшей смены", "код ошибки запрета удаления", "ПРОЙДЕН"],
            ["T07", "Удаление зоны со связанными происшествиями", "нарушение внешнего ключа, запись сохранена", "ПРОЙДЕН"],
            ["T08", "Дублирование уникального телефона", "нарушение уникальности", "ПРОЙДЕН"],
            ["T09", "Ссылка на несуществующую зону", "нарушение внешнего ключа", "ПРОЙДЕН"],
            ["T10", "Вместимость зоны должна быть больше нуля", "нарушение ограничения", "ПРОЙДЕН"],
        ],
        widths=[1.2, 6.0, 7.5, 2.7], caption="Таблица 24 - Проверки базы данных",
        sizes=11, center_cols={3})
    add_table(doc,
        ["ID", "Проверка", "Ожидаемый результат", "Итог"],
        [
            ["T11", "Окончание смены раньше начала", "нарушение ограничения", "ПРОЙДЕН"],
            ["T12", "Недопустимый переход «новое - закрыто»", "код ошибки недопустимого перехода", "ПРОЙДЕН"],
            ["T13", "Изменение зоны происшествия", "код ошибки неизменяемости", "ПРОЙДЕН"],
            ["T14", "Удаление исторического происшествия", "код ошибки запрета удаления", "ПРОЙДЕН"],
            ["T15", "Дублирование замера посещаемости", "нарушение уникальности", "ПРОЙДЕН"],
            ["T16", "Смена неактивному сотруднику", "код ошибки неактивного сотрудника", "ПРОЙДЕН"],
            ["T17", "Формат кода оборудования", "нарушение ограничения", "ПРОЙДЕН"],
            ["T18", "Целостность демонстрационной базы", "целостность и внешние ключи в норме, 64 записи", "ПРОЙДЕН"],
            ["T19", "Решение закрытого происшествия неизменяемо", "код ошибки incident_closed_immutable", "ПРОЙДЕН"],
            ["T20", "Изменение записи журнала событий запрещено", "код ошибки incident_events_immutable", "ПРОЙДЕН"],
            ["T21", "Удаление записи журнала событий запрещено", "код ошибки incident_events_delete_forbidden", "ПРОЙДЕН"],
            ["T22", "Неактивный сотрудник при UPDATE смены запрещен", "код ошибки staff_is_inactive", "ПРОЙДЕН"],
            ["T23", "Оборудование относится к зоне происшествия", "код ошибки equipment_zone_mismatch", "ПРОЙДЕН"],
            ["T24", "Возраст происшествия по локальному времени", "возраст в диапазоне -1..2 мин", "ПРОЙДЕН"],
        ],
        widths=[1.2, 6.0, 7.5, 2.7], caption="Таблица 24 - Проверки базы данных",
        sizes=11, center_cols={3}, continuation=True)
    add_paragraph(doc,
        "Все двадцать четыре проверки пройдены. Итоговая строка протокола: "
        "«ИТОГ: ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ». Полный протокол с фактическими "
        "значениями приведён в файле docs/test_results.txt.")

    h2(doc, "5.3 Тесты репозитория")
    add_paragraph(doc,
        "Семнадцать тестов репозитория выполняются на реальной базе SQLite "
        "в нативном режиме, поэтому триггеры, представления и транзакции ведут "
        "себя так же, как на устройстве. Тесты вызывают методы репозитория, а "
        "не SQL напрямую, и проверяют как успешные сценарии, так и отклонённые "
        "операции. Перечень тестов репозитория приведён в таблице 5.3.")
    add_table(doc,
        ["№", "Проверка", "Что подтверждается"],
        [
            ["A01", "Показатели главного экрана",
             "Главный экран получает корректные показатели из демонстрационной базы"],
            ["A02", "Фильтры, поиск и сортировка происшествий",
             "Фильтры по статусу и критичности, поиск и сортировка возвращают ожидаемые строки"],
            ["A03", "Карточка происшествия с событиями",
             "Карточка содержит реквизиты, решение и историю событий"],
            ["A04", "Атомарная регистрация происшествия",
             "Регистрация создаёт происшествие и событие создания в одной транзакции"],
            ["A05", "Полный жизненный цикл происшествия",
             "Полный жизненный цикл с фиксацией решения и истории"],
            ["A06", "Отклонение недопустимого перехода",
             "Переход «новое - закрыто» отклоняется, транзакция откатывается"],
            ["A07", "Загрузка зон и запрет удаления используемой зоны",
             "Загрузка зон рассчитывается, удаление используемой зоны отклоняется"],
            ["A08", "Проверка значений при изменении зоны",
             "Добавление и изменение зоны с проверкой вместимости и площади"],
            ["A09", "Отклонение пересечения смен",
             "Пересекающаяся смена отклоняется триггером"],
            ["A10", "Запрет удаления прошедшей смены",
             "Прошедшая смена защищена от удаления"],
            ["A11", "Построение трёх отчётов",
             "Три отчёта возвращают непустые и согласованные данные"],
            ["A12", "Сохранение данных после повторного открытия",
             "Изменения сохраняются после закрытия и повторного открытия базы"],
            ["A13", "Экспорт CSV с маркером порядка байтов",
             "CSV содержит маркер порядка байтов UTF-8, заголовок и строки отчёта"],
            ["A14", "Форматирование дат и статусов",
             "Даты, статусы и длительности форматируются по-русски"],
            ["A15", "Проверка целостности базы",
             "Проверка целостности, внешние ключи и количество строк корректны"],
            ["A16", "Текущий администратор и локальное время происшествия",
             "Администратор выбирается из БД, возраст нового происшествия не отрицателен"],
            ["A17", "Добавление и изменение сотрудника и оборудования",
             "Справочники staff и equipment редактируются с проверкой ограничений"],
        ],
        widths=[1.2, 7.4, 8.4], caption="Таблица 25 - Тесты репозитория",
        sizes=11, center_cols={0})
    add_paragraph(doc,
        "Все семнадцать тестов пройдены. Особое значение имеет тест A12: он "
        "закрывает соединение с базой, открывает его заново и подтверждает, "
        "что ранее сохранённое происшествие осталось на месте. Это "
        "доказывает выполнение требования о сохранении данных между запусками.")

    h2(doc, "5.4 Тесты интерфейса и скриншоты")
    add_paragraph(doc,
        "Восемь тестов интерфейса собирают экраны в среде Robolectric с нативной "
        "графикой и разрешением 411×891 dp (xxhdpi). Тест открывает экран, "
        "дожидается загрузки данных и сохраняет снимок экрана. "
        "Скриншоты используются в пояснительной записке и одновременно служат "
        "доказательством того, что экран отрисовывается без ошибок. Состав "
        "тестов интерфейса приведён в таблице 5.4. Сводный отчёт показан на "
        "рисунке 5.1.")
    add_table(doc,
        ["№", "Проверка", "Экран", "Файл"],
        [
            ["U01", "Отрисовка главного экрана", "Главный экран", "01_dashboard.png"],
            ["U02", "Отрисовка журнала", "Журнал происшествий", "02_incidents.png"],
            ["U03", "Отрисовка карточки", "Карточка происшествия", "03_incident_detail.png"],
            ["U04", "Отрисовка формы регистрации", "Форма регистрации", "04_create_incident.png"],
            ["U05", "Отрисовка экрана зон", "Зоны аквапарка", "05_zones.png"],
            ["U06", "Отрисовка экрана смен", "Смены сотрудников", "06_shifts.png"],
            ["U07", "Отрисовка трёх отчётов", "Все три отчёта", "07, 08, 09"],
            ["U08", "Отрисовка настроек", "Настройки", "10_settings.png"],
        ],
        widths=[1.2, 4.6, 5.4, 5.8], caption="Таблица 26 - Тесты интерфейса",
        sizes=11, center_cols={0})
    add_figure(doc, SHOTS / "08_report_summary.png",
               "Рисунок 14 - Сводный отчёт", 6.4)
    add_paragraph(doc,
        "Сводный отчёт на рисунке 5.1 показывает зоны, число происшествий, "
        "решённые и открытые записи, среднее время решения и пик "
        "посещаемости. Благодаря LEFT JOIN в отчёт попадает и зона «Пальмы», "
        "у которой нет происшествий: значения агрегатов при этом равны нулю. "
        "Это подтверждает корректность обработки пустых групп.")

    h2(doc, "5.5 Сводные результаты")
    add_paragraph(doc,
        "Результаты автоматических проверок сведены в таблицу 5.5. Ошибок не "
        "выявлено; все требования, для которых предусмотрена автоматическая "
        "проверка, подтверждены.")
    add_table(doc,
        ["Набор проверок", "Всего", "Пройдено", "Ошибок", "Команда"],
        [
            ["База данных", "24", "24", "0", "python tools\\test_database.py"],
            ["Репозиторий", "17", "17", "0", "gradlew.bat testDebugUnitTest"],
            ["Интерфейс", "8", "8", "0", "gradlew.bat testDebugUnitTest"],
            ["SQL-запросы", "13", "13", "0", "python tools\\run_queries.py"],
            ["Итого", "62", "62", "0", "—"],
        ],
        widths=[5.4, 2.0, 2.4, 2.0, 5.2], caption="Таблица 27 — Сводка результатов",
        sizes=9, center_cols={1, 2, 3})
    add_paragraph(doc,
        "Дополнительно вручную проверены установка APK, поворот экрана, "
        "открытие CSV в Excel, восстановление демонстрационных данных и "
        "поведение при пустом результате поиска. Замечаний не выявлено. "
        "Ограничением среды разработки является отсутствие эмулятора с "
        "аппаратным ускорением, поэтому проверка на реальном устройстве "
        "выполнялась только сборкой APK и тестами Robolectric; этот факт "
        "отражён в разделе ограничений.")

    h2(doc, "5.6 Ограничения и направления развития")
    add_paragraph(doc,
        "Проект реализован как локальное однопользовательское АРМ. "
        "Многопользовательский режим с общей серверной базой, "
        "аутентификация и разграничение прав, синхронизация между "
        "устройствами и push-уведомления выходят за рамки задания и могут "
        "стать направлениями развития. Схема базы данных уже содержит "
        "признак руководящей должности и авторов событий, поэтому переход к "
        "ролевой модели не потребует перестройки основных таблиц.")


# ---------------------------------------------------------------------------
#  Раздел 6
# ---------------------------------------------------------------------------

def conclusion(doc: Document) -> None:
    h1(doc, "Заключение")
    add_paragraph(doc,
        "В ходе курсового проекта разработано мобильное автоматизированное "
        "рабочее место администратора аквапарка на платформе Android с "
        "локальной реляционной базой данных SQLite. Цель работы достигнута, "
        "все поставленные задачи решены.")
    add_paragraph(doc,
        "Проанализирована предметная область, выделены десять сущностей и "
        "сформулированы двенадцать функциональных и восемь нефункциональных "
        "требований, для каждого требования указан способ проверки. "
        "Спроектирована база данных из десяти таблиц, приведённая к третьей "
        "нормальной форме; построены модель «сущность - связь» и логическая модель, составлен "
        "словарь данных и описана политика удаления.")
    add_paragraph(doc,
        "SQL-часть включает скрипты схемы и наполнения, тринадцать триггеров, "
        "шесть индексов, три представления, тринадцать запросов по всем "
        "категориям задания и три отчёта. Обоснование индекса подтверждено "
        "планом EXPLAIN QUERY PLAN. Демонстрационная база содержит 64 "
        "происшествия и 186 событий истории, что превышает требуемые 50 "
        "операций.")
    add_paragraph(doc,
        "Приложение реализовано на Kotlin с интерфейсом Jetpack Compose "
        "Material 3. Оно обеспечивает регистрацию и обработку происшествий, "
        "контроль зон и смен, три отчёта с экспортом CSV, валидацию форм, "
        "понятные сообщения об ошибках и пустые состояния. Данные хранятся "
        "локально и сохраняются после перезапуска.")
    add_paragraph(doc,
        "Автоматические проверки подтвердили работоспособность: 24 проверки "
        "базы данных, 17 тестов репозитория и 8 тестов интерфейса пройдены без "
        "ошибок. Собрано диагностическое APK, сформированы экранные формы и "
        "протоколы испытаний.")
    add_paragraph(doc,
        "Практическая значимость работы состоит в готовом к установке "
        "приложении, воспроизводимых SQL-скриптах и тестах. Направлениями "
        "развития являются многопользовательский режим с серверной базой, "
        "разграничение прав и синхронизация данных между устройствами.")


def sources(doc: Document) -> None:
    h1(doc, "Список использованных источников")
    items = [
        "Дейт, К. Дж. Введение в системы баз данных : пер. с англ. — 8-е изд. — "
        "М. : Вильямс, 2019. — 1328 с.",
        "Кузнецов, С. Д. Основы баз данных : учебное пособие. — 2-е изд. — "
        "М. : Интернет-Университет информационных технологий, 2018. — 484 с.",
        "Коннолли, Т. Базы данных. Проектирование, реализация и сопровождение. "
        "Теория и практика : пер. с англ. — 6-е изд. — М. : Вильямс, 2020. — 1440 с.",
        "ГОСТ 2.105-95. Единая система конструкторской документации. Общие "
        "требования к текстовым документам. — М. : Изд-во стандартов, 1996.",
        "ГОСТ 19.201-78. Единая система программной документации. Техническое "
        "задание. Требования к содержанию и оформлению. — М. : Изд-во стандартов, 1980.",
        "SQLite Documentation. SQL As Understood by SQLite [Электронный ресурс]. — "
        "URL: https://www.sqlite.org/lang.html (дата обращения: 10.12.2026).",
        "SQLite Documentation. Foreign Key Support [Электронный ресурс]. — "
        "URL: https://www.sqlite.org/foreignkeys.html (дата обращения: 10.12.2026).",
        "SQLite Documentation. Query Planning and the EXPLAIN QUERY PLAN Command "
        "[Электронный ресурс]. — URL: https://www.sqlite.org/eqp.html "
        "(дата обращения: 11.12.2026).",
        "Android Developers. Save data using SQLite [Электронный ресурс]. — "
        "URL: https://developer.android.com/training/data-storage/sqlite "
        "(дата обращения: 11.12.2026).",
        "Android Developers. Jetpack Compose [Электронный ресурс]. — "
        "URL: https://developer.android.com/jetpack/compose (дата обращения: 12.12.2026).",
        "Android Developers. Guide to app architecture [Электронный ресурс]. — "
        "URL: https://developer.android.com/topic/architecture "
        "(дата обращения: 12.12.2026).",
        "Kotlin Documentation [Электронный ресурс]. — "
        "URL: https://kotlinlang.org/docs/home.html (дата обращения: 12.12.2026).",
        "Robolectric. User Guide [Электронный ресурс]. — "
        "URL: https://robolectric.org/ (дата обращения: 13.12.2026).",
        "Gradle Build Tool Documentation [Электронный ресурс]. — "
        "URL: https://docs.gradle.org/current/userguide/userguide.html "
        "(дата обращения: 13.12.2026).",
        "Material Design 3 [Электронный ресурс]. — "
        "URL: https://m3.material.io/ (дата обращения: 13.12.2026).",
    ]
    for index, item in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(1.5)
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.2
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(clean_text(f"[{index}] {item}"))
        set_run_font(run, BODY_SIZE)


def appendix_a(doc: Document) -> None:
    set_chapter("А")
    appendix_title_page(doc, "А", "ТЕКСТ ПРОГРАММЫ",
                        "(в открытом репозитории GitHub)")
    appendix_heading(doc, "АННОТАЦИЯ", new_page=True, before=6, after=39)
    add_paragraph(doc,
        "В разработанном проекте реализовано мобильное автоматизированное "
        "рабочее место администратора аквапарка «Волна» на платформе Android "
        "с локальной реляционной базой данных SQLite. Приложение обеспечивает "
        "ведение справочников сотрудников и оборудования, регистрацию и "
        "обработку происшествий с контролем допустимых переходов статусов, "
        "учёт загрузки зон, планирование смен, формирование оперативного, "
        "сводного и проблемного отчётов и экспорт данных в CSV. База данных "
        "содержит 10 таблиц, приведённых к третьей нормальной форме, "
        "13 триггеров, 6 индексов и 3 представления. Автоматизированные "
        "проверки включают 24 проверки базы данных, 17 тестов репозитория и "
        "8 тестов интерфейса; все проверки пройдены.")
    appendix_heading(doc, "СОДЕРЖАНИЕ", new_page=True, before=6, after=24)
    for title, page in APPENDIX_A_PAGES.items():
        appendix_toc_entry(doc, title, page)
    appendix_heading(doc, "А.1 Репозиторий проекта", new_page=True, before=6)
    add_paragraph(doc,
        "Исходный код проекта опубликован в открытом репозитории GitHub по "
        "адресу https://github.com/Mishanya2281337/database-simulator. "
        "Репозиторий содержит мобильное приложение, SQL-скрипты, инструменты "
        "сборки, пояснительную записку и протоколы тестирования. Основная "
        "ветка называется main; все материалы курсового проекта размещены в "
        "ней.")
    add_paragraph(doc,
        "Репозиторий является общедоступным и не требует авторизации для "
        "просмотра. Для получения локальной копии используется команда "
        "клонирования git clone с адресом репозитория, указанным выше.")
    appendix_heading(doc, "А.2 Структура проекта")
    add_paragraph(doc,
        "Каталог проекта разделён по назначению. В корне расположены файлы "
        "сборки и описания, а прикладной код, скрипты базы данных, "
        "документация и служебные инструменты вынесены в отдельные каталоги. "
        "Общая структура показана ниже:")


def appendix_a_rest(doc: Document) -> None:
    add_code(doc, """PBZ
|- app/                 мобильное приложение
|  |- src/              исходный код и ресурсы
|  `- test/             автоматические тесты
|- db/                  SQL-скрипты базы
|- docs/                документация
|- tools/               служебные скрипты
|- gradle/              обёртка системы сборки
|- README.md            описание проекта
|- build.gradle.kts     корневая сборка
|- settings.gradle.kts  список модулей
`- gradlew.bat          запуск сборки""")
    appendix_heading(doc, "А.3 Назначение корневых каталогов")
    add_paragraph(doc,
        "Назначение корневых каталогов и файлов проекта приведено в "
        "таблице А.1.")
    add_table(doc,
        ["Каталог или файл", "Назначение"],
        [
            ["app", "Исходный код мобильного приложения, ресурсы, встроенная "
             "база данных и автоматические тесты."],
            ["db", "Скрипты создания схемы, наполнения, запросов, отчётов и "
             "демонстрационных операций."],
            ["docs", "Пояснительная записка, диаграммы, экранные формы и "
             "протоколы тестирования."],
            ["tools", "Генератор данных, сборка базы, проверки, отрисовка "
             "диаграмм и упаковка проекта."],
            ["gradle", "Файлы обёртки Gradle, обеспечивающие воспроизводимую "
             "сборку."],
            ["README.md", "Краткое описание проекта, порядок сборки и ссылки "
             "на материалы."],
            ["build.gradle.kts", "Корневая конфигурация сборки и подключение "
             "модулей."],
            ["settings.gradle.kts", "Перечень модулей проекта."],
        ],
        widths=[4.2, 13.2], caption="Таблица 1 - Состав корневого каталога проекта",
        sizes=11)
    appendix_heading(doc, "А.4 Ссылка на репозиторий и QR-код")
    add_paragraph(doc,
        "Репозиторий доступен по ссылке: "
        "https://github.com/Mishanya2281337/database-simulator. "
        "Для быстрого перехода со смартфона достаточно отсканировать QR-код "
        "на рисунке А.1.")
    add_figure(doc, DIAG / "github_qr.png",
               "Рисунок 1 - QR-код репозитория проекта", 5.0)
    appendix_heading(doc, "А.5 Порядок проверки материалов")
    add_paragraph(doc,
        "Материалы проекта удобно проверять в следующем порядке:")
    add_bullets(doc, [
        "открыть репозиторий и убедиться, что все файлы находятся в ветке main;",
        "клонировать репозиторий или скачать его архив на локальный компьютер;",
        "проверить наличие каталогов app, db, docs и tools;",
        "собрать проект командой gradlew assembleDebug;",
        "запустить проверки базы данных и автоматические тесты приложения;",
        "открыть пояснительную записку и протоколы тестирования;",
        "установить APK на устройство и пройти сценарии из приложения Б.",
    ])
    add_paragraph(doc,
        "Такой порядок позволяет последовательно проверить структуру проекта, "
        "работоспособность сборки, корректность базы данных и соответствие "
        "приложения описанным требованиям.")


def appendix_b(doc: Document) -> None:
    set_chapter("Б")
    appendix_title_page(doc, "Б", "РУКОВОДСТВО ПОЛЬЗОВАТЕЛЯ",
                        "(для администратора смены)")
    appendix_heading(doc, "АННОТАЦИЯ", new_page=True, before=6, after=39)
    add_paragraph(doc,
        "Приложение содержит руководство пользователя по установке "
        "мобильного АРМ администратора аквапарка, работе с основными "
        "экранами и обслуживанию локальной базы данных. Инструкция "
        "рассчитана на администратора смены, впервые открывающего "
        "приложение, и описывает полный рабочий процесс: от первого запуска "
        "и регистрации происшествия до формирования отчётов и экспорта CSV.")
    appendix_heading(doc, "СОДЕРЖАНИЕ", new_page=True, before=6, after=24)
    for title, page in APPENDIX_B_PAGES.items():
        appendix_toc_entry(doc, title, page)
    appendix_heading(doc, "Б.1 Установка и первый запуск", new_page=True, before=6)
    add_paragraph(doc,
        "Для установки скопируйте файл app-debug.apk на устройство Android "
        "8.0 или новее, разрешите установку из неизвестных источников и "
        "откройте файл. При первом запуске приложение копирует "
        "демонстрационную базу из встроенных ресурсов в свой приватный "
        "каталог и открывает главный экран. Доступ к сети не требуется.")
    add_paragraph(doc,
        "Если приложение уже установлено и нужно вернуть исходные данные, "
        "откройте «Настройки» и нажмите «Восстановить демо-данные». "
        "Подтвердите действие: текущая база будет заменена исходной. При "
        "обновлении APK с новой версией схемы локальная демо-база обновляется "
        "автоматически.")
    appendix_heading(doc, "Б.2 Главный экран")
    add_paragraph(doc,
        "Главный экран показывает текущую дату, имя текущего администратора "
        "и четыре показателя: открытые происшествия, происшествия высокой "
        "критичности, перегруженные зоны и просроченные проверки "
        "оборудования. Ниже расположены последние происшествия и кнопки "
        "быстрых действий. Нажмите на происшествие, чтобы открыть карточку, "
        "или на кнопку «Происшествие», чтобы зарегистрировать новое.")


def appendix_b_rest(doc: Document) -> None:
    appendix_heading(doc, "Б.3 Работа с происшествиями")
    add_paragraph(doc,
        "В журнале происшествий доступны поиск по зоне, типу и описанию, "
        "фильтры по статусу, минимальной критичности и периоду (7, 30, "
        "90 дней или «Все»), а также сортировка по дате, критичности и "
        "длительности. Кнопка «Сбросить фильтры» возвращает параметры по "
        "умолчанию; произвольные даты задаются полями «Начало» и «Конец».")
    add_paragraph(doc,
        "Для регистрации происшествия нажмите «Происшествие», выберите зону и "
        "тип, при необходимости укажите оборудование. Критичность "
        "подставляется по типу, но её можно изменить. Введите описание длиной "
        "не менее пяти символов и нажмите «Зарегистрировать».")
    add_paragraph(doc,
        "В карточке происшествия доступны действия по текущему статусу. "
        "Последовательность работы: «Взять в работу», «Зафиксировать "
        "решение» (введите текст решения), «Закрыть». Если решение "
        "оказалось неверным до закрытия, нажмите «Вернуть в работу». Каждое "
        "действие добавляет запись в историю с автором и временем. Закрытое "
        "происшествие изменить нельзя.")

    appendix_heading(doc, "Б.4 Зоны")
    add_paragraph(doc,
        "Раздел «Зоны» показывает загрузку каждой зоны в процентах. Зелёный "
        "индикатор означает нормальную загрузку, оранжевый — выше 80 %, "
        "красный — превышение вместимости. Нажмите на зону, чтобы изменить "
        "название, тип, площадь, вместимость или статус. Кнопка добавления "
        "создаёт новую зону. Удалить можно только зону без связанных записей; "
        "иначе приложение пояснит, что с зоной связаны данные.")

    appendix_heading(doc, "Б.5 Смены")
    add_paragraph(doc,
        "Раздел «Смены» показывает расписание по дням с переключением недели. "
        "Для назначения смены выберите сотрудника, зону, дату, введите время "
        "начала в формате ЧЧ:ММ и длительность от 1 до 12 часов. Приложение "
        "не позволит назначить смену неактивному сотруднику или допустить "
        "пересечение смен. При ошибке диалог остаётся открытым с введёнными "
        "данными и показывает сообщение. Отмена смены выполняется только "
        "после подтверждения; прошедшие смены остаются в истории.")

    appendix_heading(doc, "Б.6 Отчёты и экспорт")
    add_paragraph(doc,
        "В разделе «Отчёты» три вкладки. Оперативный отчёт показывает "
        "незавершённые происшествия с ответственным и возрастом; "
        "минимальная критичность выбирается в верхней части экрана. Сводный "
        "отчёт строится за период (7, 30 или 90 дней) и содержит показатели "
        "по зонам, реестр происшествий, сводку Q06, пиковую посещаемость "
        "Q07 и нагрузку сотрудников Q08. Проблемный отчёт объединяет "
        "перегрузку зон, просроченные происшествия и оборудование без "
        "проверки более 30 дней, а также перечень оборудования Q05 и зоны "
        "без происшествий Q09; порог просрочки задаётся в минутах. При "
        "неверном периоде выводится поясняющее сообщение.")
    add_paragraph(doc,
        "Кнопки выгрузки в верхней панели и внизу экрана формируют CSV и "
        "открывают системное окно «Поделиться»; ошибки выгрузки выводятся "
        "в snackbar. Файл создаётся в кэше приложения, кодировка UTF-8 с BOM "
        "и разделитель «;» обеспечивают корректное открытие в Excel.")

    appendix_heading(doc, "Б.7 Настройки и обслуживание")
    add_paragraph(doc,
        "Экран настроек показывает версию приложения, версию схемы, путь к "
        "файлу базы и размер, а также количество записей в каждой таблице. "
        "Здесь же выполняется восстановление демонстрационных данных. "
        "Приложение не требует резервного копирования вручную: файл базы "
        "находится в приватном каталоге и сохраняется между запусками; при "
        "необходимости его можно скопировать средствами отладки.")
    add_paragraph(doc,
        "В разделе «Справочники» доступен экран «Сотрудники и оборудование»: "
        "просмотр, добавление и редактирование сотрудников (ФИО, должность, "
        "телефон, дата приёма, активность) и оборудования (код, зона, вид, "
        "дата установки, состояние).")

    appendix_heading(doc, "Б.8 Типовые проблемы и способы их устранения")
    add_paragraph(doc,
        "Большинство затруднений при работе связано с настройками устройства "
        "или с выбранными фильтрами. Типовые ситуации, их причины и действия "
        "пользователя приведены в таблице Б.1.")
    add_table(doc,
        ["Ситуация", "Причина", "Действие"],
        [
            ["Приложение не устанавливается", "Запрещена установка из "
             "неизвестных источников", "Разрешить установку в настройках "
             "безопасности устройства"],
            ["После обновления нет данных", "База не скопирована при первом "
             "запуске", "Открыть настройки и восстановить демонстрационные данные"],
            ["Журнал происшествий пуст", "Действует фильтр по статусу или "
             "периоду", "Сбросить фильтры и повторить поиск"],
            ["Отчёт не формируется", "Не задан или неверно задан период",
             "Указать корректные даты начала и окончания"],
            ["CSV открывается с искажениями", "Выбрана неверная кодировка при "
             "импорте", "Указать кодировку UTF-8 в программе просмотра"],
            ["Смена не создаётся", "Пересечение смен или неактивный сотрудник",
             "Выбрать другое время или активного сотрудника"],
            ["Происшествие не закрывается", "Не заполнено решение", "Указать "
             "решение и время, затем повторить переход"],
        ],
        widths=[4.6, 6.2, 6.6],
        caption="Таблица 1 - Типовые проблемы и способы их устранения",
        sizes=11)
    add_paragraph(doc,
        "Если проблема не описана в таблице, следует проверить журнал ошибок "
        "приложения и убедиться, что используется актуальная версия сборки. "
        "Демонстрационные данные можно восстановить в любой момент, поэтому "
        "ошибочные изменения не приводят к потере работоспособности приложения. "
        "Для диагностики полезно открыть сведения о версии в настройках и "
        "сравнить их с описанием, приведённым в пояснительной записке. Если "
        "ошибка повторяется после восстановления данных, следует сохранить "
        "журнал и обратиться к руководителю проекта.")


# ---------------------------------------------------------------------------
#  Заключение, источники, приложения
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
#  Сборка документа
# ---------------------------------------------------------------------------

def main() -> None:
    doc = Document()
    setup_styles(doc)
    configure_section(doc.sections[0])
    title_section = doc.sections[0]
    title_section.top_margin = Cm(1.0)
    title_section.bottom_margin = Cm(1.0)
    title_section.left_margin = Cm(2.0)
    title_section.right_margin = Cm(2.0)
    set_page_border(title_section)

    props = doc.core_properties
    props.title = "Разработка мобильного АРМ администратора аквапарка"
    props.subject = "Курсовой проект по дисциплине «Базы данных»"
    props.author = "Студент"
    props.keywords = "Android, Kotlin, SQLite, базы данных, аквапарк, АРМ"
    props.comments = "Пояснительная записка к курсовому проекту"

    # Автоматическое обновление полей (содержания и номеров страниц) при открытии.
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)

    hyphenation = OxmlElement("w:autoHyphenation")
    hyphenation.set(qn("w:val"), "true")
    settings.append(hyphenation)

    hyphen_zone = OxmlElement("w:hyphenationZone")
    hyphen_zone.set(qn("w:val"), "142")
    settings.append(hyphen_zone)

    title_page(doc)

    # Рецензия на обратной стороне титульного листа: без рамки.
    review_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(review_section, bottom=2.0)
    review_section.top_margin = Cm(2.0)
    review_section.left_margin = Cm(2.0)
    review_section.right_margin = Cm(2.0)
    review_page(doc)

    # Бланк задания (2 листа) после рецензии, без рамки и колонтитулов.
    assignment_sheet(doc)

    # Содержание: полная основная надпись, поэтому нижнее поле увеличено,
    # чтобы текст не заходил на штамп.
    toc_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(toc_section, bottom=5.5)

    heading = doc.add_paragraph()
    heading.paragraph_format.first_line_indent = Cm(0)
    heading.paragraph_format.space_before = Pt(0)
    heading.paragraph_format.space_after = Pt(0)
    run = heading.add_run("СОДЕРЖАНИЕ")
    set_run_font(run, BODY_SIZE, bold=True)
    add_toc(doc)

    # Основная часть: упрощённая основная надпись.
    body_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(body_section, bottom=3.0)

    introduction(doc)
    chapter_analysis(doc)
    chapter_design(doc)
    chapter_sql(doc)
    chapter_app(doc)
    chapter_testing(doc)
    conclusion(doc)
    sources(doc)

    # Приложения А и Б: по образцу «Приложение А пример.docx» — без рамки
    # и штампа, с верхним колонтитулом (шифр и номер страницы).
    appendix_a_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_appendix_section(appendix_a_section)
    appendix_a(doc)
    appendix_a_rest(doc)

    appendix_b_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_appendix_section(appendix_b_section)
    appendix_b(doc)
    appendix_b_rest(doc)

    setup_gost_headers(doc)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"Документ сохранён: {OUT}")


if __name__ == "__main__":
    main()

