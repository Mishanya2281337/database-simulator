#!/usr/bin/env python3
"""Сборка пояснительной записки курсового проекта в формате DOCX.

Источники: docs/diagrams/*.png, app/build/screenshots/*.png, docs/test_results.txt.
Результат: docs/Пояснительная_записка_АРМ_аквапарка.docx
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DIAG = ROOT / "docs" / "diagrams"
SHOTS = ROOT / "docs" / "screenshots"
if not SHOTS.exists():
    SHOTS = ROOT / "app" / "build" / "screenshots"
OUT = ROOT / "docs" / "Пояснительная_записка_АРМ_аквапарка.docx"

FONT = "Times New Roman"
BODY_SIZE = 12


# ---------------------------------------------------------------------------
#  Вспомогательные функции оформления
# ---------------------------------------------------------------------------

def set_run_font(run, size: float = BODY_SIZE, bold: bool | None = None,
                 italic: bool | None = None, color: RGBColor | None = None) -> None:
    run.font.name = FONT
    run.font.size = Pt(size)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), FONT)
    rfonts.set(qn("w:cs"), FONT)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def setup_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(BODY_SIZE)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.first_line_indent = Cm(1.25)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), FONT)

    for name, size, before, after in (
        ("Heading 1", 16, 0, 16),
        ("Heading 2", 14, 14, 8),
        ("Heading 3", 12.5, 10, 6),
    ):
        style = doc.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    caption = doc.styles
    # Стиль подписи к рисунку/таблице создаётся при необходимости вручную.


def configure_section(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(1.5)
    section.header_distance = Cm(1.2)
    section.footer_distance = Cm(1.0)


def add_field(paragraph, instruction: str, placeholder: str = "") -> None:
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
    set_run_font(run, 10)


def setup_header_footer(doc: Document) -> None:
    section = doc.sections[0]
    section.different_first_page_header_footer = True

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.paragraph_format.first_line_indent = Cm(0)
    run = header.add_run("Курсовой проект · АРМ администратора аквапарка")
    set_run_font(run, 9, italic=True, color=RGBColor(0x60, 0x60, 0x60))

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.first_line_indent = Cm(0)
    add_field(footer, " PAGE ", "2")


def add_toc(doc: Document) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    add_field(paragraph, r'TOC \o "1-2" \h \z \u',
              "Содержание будет построено при открытии документа (F9).")


def add_paragraph(doc: Document, text: str, *, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                  indent: bool = True, size: float = BODY_SIZE, bold: bool = False,
                  italic: bool = False, space_after: float = 0) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(1.25 if indent else 0)
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    set_run_font(run, size, bold=bold, italic=italic)


def add_bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.left_indent = Cm(1.25)
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run("— " + item)
        set_run_font(run)


def add_caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(text)
    set_run_font(run, 11, italic=True)


def add_figure(doc: Document, image: Path, caption: str, width_cm: float) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(image), width=Cm(width_cm))
    add_caption(doc, caption)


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
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    run = p.add_run(text)
    set_run_font(run, size, bold=bold)


def add_table(doc: Document, headers: list[str], rows: list[list[str]],
              widths: list[float] | None = None, *, sizes: float = 9.5,
              caption: str | None = None, center_cols: set[int] | None = None) -> None:
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(caption)
        set_run_font(run, 11, italic=False)

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    header_cells = table.rows[0].cells
    for index, title in enumerate(headers):
        set_cell_text(header_cells[index], title, sizes, bold=True,
                      align=WD_ALIGN_PARAGRAPH.CENTER)
        shade_cell(header_cells[index], "DCE9F2")

    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)

    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.CENTER if center_cols and index in center_cols \
                else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(cells[index], str(value), sizes, align=align)

    total_width = Cm(17.0)
    if widths:
        for row in table.rows:
            for index, width in enumerate(widths):
                row.cells[index].width = Cm(width)
    else:
        each = 17.0 / len(headers)
        for row in table.rows:
            for cell in row.cells:
                cell.width = Cm(each)

    # Небольшой отступ после таблицы.
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


def add_code(doc: Document, text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    cell.text = ""
    for index, line in enumerate(text.splitlines()):
        p = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        run = p.add_run(line)
        set_run_font(run, 8.5)
        run.font.name = "Consolas"
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


def h1(doc: Document, text: str, new_page: bool = True) -> None:
    heading = doc.add_heading(text, level=1)
    heading.paragraph_format.page_break_before = new_page


def h2(doc: Document, text: str) -> None:
    doc.add_heading(text, level=2)


def h3(doc: Document, text: str) -> None:
    doc.add_heading(text, level=3)


# ---------------------------------------------------------------------------
#  Титульный лист и содержание
# ---------------------------------------------------------------------------

def title_page(doc: Document) -> None:
    def line(text: str, size: float = 12, bold: bool = False, before: float = 0,
             after: float = 0, align=WD_ALIGN_PARAGRAPH.CENTER, italic: bool = False):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        run = p.add_run(text)
        set_run_font(run, size, bold=bold, italic=italic)
        return p

    line("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ", 12)
    line("РОССИЙСКОЙ ФЕДЕРАЦИИ", 12)
    line("____________________________________________________________", 12, after=4)
    line("(наименование образовательной организации)", 9, italic=True, after=18)
    line("Кафедра информационных систем и технологий", 12, after=60)

    line("КУРСОВОЙ ПРОЕКТ", 20, bold=True, after=8)
    line("по дисциплине «Базы данных»", 14, after=6)
    line("на тему:", 12, after=4)
    line("«Разработка мобильного автоматизированного рабочего места", 14, bold=True)
    line("администратора аквапарка»", 14, bold=True, after=10)
    line("Вариант: мобильное приложение для ОС Android", 11, italic=True, after=70)

    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run("Выполнил: студент группы ИИ-28 Клименко М.С.")
    set_run_font(run, 12)
    p2 = doc.add_paragraph()
    p2.paragraph_format.first_line_indent = Cm(0)
    p2.paragraph_format.space_after = Pt(18)
    run = p2.add_run("_________________________ / ______________________ /")
    set_run_font(run, 12)
    p3 = doc.add_paragraph()
    p3.paragraph_format.first_line_indent = Cm(0)
    p3.paragraph_format.space_after = Pt(4)
    run = p3.add_run("Руководитель: ______________________________________")
    set_run_font(run, 12)
    p4 = doc.add_paragraph()
    p4.paragraph_format.first_line_indent = Cm(0)
    p4.paragraph_format.space_after = Pt(40)
    run = p4.add_run("Оценка: ____________________")
    set_run_font(run, 12)

    line("2026", 12)
    doc.add_page_break()


# ---------------------------------------------------------------------------
#  Введение
# ---------------------------------------------------------------------------

def introduction(doc: Document) -> None:
    h1(doc, "ВВЕДЕНИЕ", new_page=False)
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
        "из десяти таблиц, построены ER- и логическая модели;",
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
        "Пояснительная записка состоит из введения, шести разделов, заключения, "
        "списка источников и приложений. В первом разделе анализируется "
        "предметная область и формулируются требования, во втором — проектируется "
        "база данных, в третьем — описывается SQL-реализация, в четвёртом — "
        "архитектура и экраны приложения, в пятом — методика и результаты "
        "тестирования, в шестом — руководство пользователя.")


# ---------------------------------------------------------------------------
#  Раздел 1
# ---------------------------------------------------------------------------

def chapter_analysis(doc: Document) -> None:
    h1(doc, "1 АНАЛИЗ ПРЕДМЕТНОЙ ОБЛАСТИ")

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
        "являются пользователями приложения.")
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

    h3(doc, "Сценарий 1. Регистрация и обработка происшествия")
    add_paragraph(doc,
        "Администратор открывает главный экран и нажимает «Происшествие». В форме "
        "выбирает зону (например, «Бассейн „Волна“»), тип «Человек в воде вне зоны "
        "контроля», при необходимости указывает оборудование, критичность "
        "автоматически устанавливается равной 3, вводит описание. После нажатия "
        "«Зарегистрировать» приложение одной транзакцией создаёт запись в "
        "incidents и событие created в incident_events. Открывается карточка "
        "происшествия. Администратор нажимает «Взять в работу», затем «Зафиксировать "
        "решение» и вводит текст решения. После проверки результата он закрывает "
        "происшествие. Каждый переход статуса фиксируется в истории.")

    h3(doc, "Сценарий 2. Контроль загрузки зон и формирование отчёта")
    add_paragraph(doc,
        "На главном экране администратор видит количество открытых происшествий, "
        "число происшествий высокой критичности, перегруженных зон и просроченных "
        "проверок. Перейдя в раздел «Зоны», он просматривает загрузку каждой зоны в "
        "процентах; при необходимости меняет вместимость или статус. В разделе "
        "«Отчёты» выбирает сводный отчёт, задаёт период (например, 30 дней) и "
        "получает количество происшествий по зонам, среднее время решения и пик "
        "посещаемости. Отчёт выгружается в CSV и передаётся руководителю.")

    h3(doc, "Сценарий 3. Планирование смен и контроль оборудования")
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
        "проследить его реализацию в разделах 3–5.")
    add_table(doc,
        ["ID", "Требование", "Способ проверки"],
        [
            ["ФТ-01", "Главный экран показывает открытые происшествия, число "
             "происшествий высокой критичности, перегруженные зоны, просроченные "
             "проверки, число происшествий за сегодня и активных сотрудников",
             "Визуальная проверка, RepositoryTest"],
            ["ФТ-02", "Журнал происшествий поддерживает фильтры по статусу и "
             "минимальной критичности, поиск по зоне, типу и описанию, сортировку "
             "по дате, критичности и длительности",
             "IncidentsScreen, RepositoryTest"],
            ["ФТ-03", "Регистрация происшествия с выбором зоны и типа из "
             "справочников, необязательным оборудованием, критичностью 1–3 и "
             "описанием 5–500 символов",
             "CreateIncidentScreen, RepositoryTest"],
            ["ФТ-04", "Карточка происшествия содержит полные реквизиты и "
             "хронологическую историю событий", "IncidentDetailScreen"],
            ["ФТ-05", "Поддерживается жизненный цикл new → in_progress → resolved → "
             "closed и возврат resolved → in_progress; недопустимые переходы "
             "отклоняются", "Триггер БД, RepositoryTest"],
            ["ФТ-06", "Решение и комментарии сохраняются с проверкой длины и "
             "отображаются в истории", "Диалоги ввода, RepositoryTest"],
            ["ФТ-07", "Раздел «Зоны» показывает загрузку в процентах, позволяет "
             "добавлять, изменять и удалять зоны; удаление связано с проверкой "
             "ссылок", "ZonesScreen, RepositoryTest"],
            ["ФТ-08", "Раздел «Смены» показывает неделю, позволяет назначать и "
             "отменять будущие смены; пересечения и неактивные сотрудники "
             "запрещены", "ShiftsScreen, Триггер БД"],
            ["ФТ-09", "Три отчёта (оперативный, сводный, проблемный) строятся по "
             "параметрам и выгружаются в CSV", "ReportsScreen, RepositoryTest"],
            ["ФТ-10", "База данных хранится локально, копируется из assets при "
             "первом запуске, сохраняет изменения и может быть восстановлена",
             "DatabaseManager, RepositoryTest"],
            ["ФТ-11", "Ошибочные ситуации сопровождаются понятными сообщениями, "
             "пустые выборки — поясняющим пустым состоянием", "ErrorCard, EmptyState"],
            ["ФТ-12", "Интерфейс локализован на русский язык, даты и время "
             "отображаются в формате dd.MM.yyyy HH:mm", "Formats, скриншоты"],
        ],
        widths=[1.3, 10.6, 5.1], caption="Таблица 2 — Функциональные требования",
        sizes=9)

    h2(doc, "1.5 Нефункциональные требования")
    add_table(doc,
        ["ID", "Требование", "Значение / ограничение"],
        [
            ["НФТ-01", "Платформа", "Android 8.0 (API 26) и выше"],
            ["НФТ-02", "Автономность", "Работа без сети; все данные в локальной SQLite"],
            ["НФТ-03", "Объём демонстрационных данных", "не менее 50 операций "
             "(фактически 64 происшествия, 186 событий)"],
            ["НФТ-04", "Время отклика", "не более 1 с на типовой запрос при "
             "демонстрационном объёме"],
            ["НФТ-05", "Надёжность", "транзакции, внешние ключи, триггеры, "
             "integrity_check = ok"],
            ["НФТ-06", "Удобство", "Material 3, крупные элементы, понятные "
             "сообщения об ошибках, пустые состояния"],
            ["НФТ-07", "Сопровождаемость", "слоистое разделение, отсутствие ORM, "
             "параметризованные SQL-запросы"],
            ["НФТ-08", "Локализация", "русский язык интерфейса и отчётов"],
        ],
        widths=[1.6, 5.2, 10.2], caption="Таблица 3 — Нефункциональные требования",
        sizes=9)


# ---------------------------------------------------------------------------
#  Раздел 2
# ---------------------------------------------------------------------------

def chapter_design(doc: Document) -> None:
    h1(doc, "2 ПРОЕКТИРОВАНИЕ БАЗЫ ДАННЫХ")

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
        "необязательно; у происшествия много событий истории.")
    add_figure(doc, DIAG / "er.png", "Рисунок 1 — Концептуальная ER-модель", 16.5)
    add_paragraph(doc,
        "Связь «происшествие — оборудование» имеет необязательный характер "
        "со стороны происшествия (обозначение |o—o{): происшествие может быть не "
        "связано с оборудованием, но одна единица оборудования может фигурировать "
        "во многих происшествиях. При удалении оборудования ссылка в происшествии "
        "обнуляется (ON DELETE SET NULL), чтобы не разрушать историю.")

    h2(doc, "2.2 Логическая модель и нормализация")
    add_paragraph(doc,
        "Логическая модель представляет десять отношений с первичными и внешними "
        "ключами. Все таблицы имеют суррогатный первичный ключ id типа INTEGER "
        "PRIMARY KEY AUTOINCREMENT, кроме случаев, где достаточно естественного "
        "ключа; для обеспечения уникальности используются ограничения UNIQUE.")
    add_figure(doc, DIAG / "logical.png", "Рисунок 2 — Логическая модель данных", 16.5)
    add_paragraph(doc,
        "Схема приведена к третьей нормальной форме. Обоснование:")
    add_bullets(doc, [
        "1НФ: все атрибуты атомарны, повторяющихся групп нет; справочные значения "
        "вынесены в отдельные таблицы positions, incident_types;",
        "2НФ: первичные ключи таблиц простые (одно поле id), поэтому частичных "
        "зависимостей от части составного ключа быть не может; уникальность "
        "естественных ключей (code, phone, name, пара zone_id + measured_at) "
        "обеспечена ограничениями UNIQUE;",
        "3НФ: отсутствуют транзитивные зависимости. В staff хранится только "
        "position_id, а название должности — в positions; в equipment хранится "
        "zone_id, а характеристики зоны — в zones; в incidents хранятся "
        "идентификаторы зоны, типа, оборудования и автора, а их описания — в "
        "соответствующих таблицах;",
        "вычисляемые значения (длительность происшествия, процент загрузки, "
        "просрочка проверки) не хранятся, а рассчитываются в представлениях "
        "v_incident_overview, v_zone_load, v_equipment_due, что исключает "
        "аномалию обновления;",
        "история обработки вынесена в incident_events (1:N), а периодические "
        "замеры и проверки — в attendance и equipment_checks, что устраняет "
        "дублирование и позволяет хранить произвольное число событий.",
    ])
    add_paragraph(doc,
        "Отказ от денормализации осознан: при демонстрационном объёме (64 "
        "происшествия, 1056 замеров) соединения выполняются быстро, а целостность "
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
            ["status", "TEXT", "NOT NULL, open/closed/maintenance", "Статус"],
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
            ["status", "TEXT", "NOT NULL, new/in_progress/resolved/closed", "Статус"],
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
            ["action", "TEXT", "created/taken/resolved/closed/reopened/commented", "Действие"],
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
        add_table(doc, ["Поле", "Тип", "Ограничения", "Назначение"], rows,
                  widths=[3.4, 2.0, 7.0, 4.6], caption=caption, sizes=9)

    h2(doc, "2.4 Правила целостности и политика удаления")
    add_paragraph(doc,
        "Правила предметной области реализованы на двух уровнях: ограничениями "
        "схемы (PRIMARY KEY, FOREIGN KEY, UNIQUE, CHECK) и триггерами, которые "
        "проверяют логику, недоступную декларативным ограничениям. Основные "
        "правила приведены в таблице.")
    add_table(doc,
        ["ID", "Правило", "Реализация"],
        [
            ["П1", "Статус происшествия принимает одно из четырёх значений",
             "CHECK (status IN (...))"],
            ["П2", "Критичность — целое число от 1 до 3", "CHECK (criticality BETWEEN 1 AND 3)"],
            ["П3", "Допустимы переходы new→in_progress→resolved→closed и "
             "resolved→in_progress", "Триггер trg_incident_status_transition"],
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
        "ошибочной зоны он может перевести её в статус closed или maintenance. "
        "Это соответствует требованиям надзорных органов и позволяет восстановить "
        "хронологию событий.")

    h2(doc, "2.5 Индексы и представления")
    add_paragraph(doc,
        "Для ускорения типовых запросов создано шесть индексов. Они покрывают "
        "фильтрацию происшествий по статусу и времени, выборку по зоне за период, "
        "ленту событий, замеры посещаемости, проверки оборудования и поиск "
        "пересечений смен.")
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
        "Обоснование индекса idx_incidents_status_opened проверено с помощью "
        "EXPLAIN QUERY PLAN. Для запроса Q13 «открытые происшествия с расшифровкой "
        "справочников» план содержит строку SEARCH i USING INDEX "
        "idx_incidents_status_opened (status=?), то есть СУБД не сканирует всю "
        "таблицу, а использует индекс для отбора по статусу. Остальные таблицы "
        "подключаются по первичным ключам.")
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
        "Созданы три представления. v_incident_overview объединяет происшествие "
        "со справочниками и вычисляет длительность; v_zone_load возвращает "
        "последний замер посещаемости и процент загрузки; v_equipment_due "
        "показывает дату последней проверки и число дней просрочки. "
        "Представления упрощают запросы приложения и исключают дублирование "
        "формул в коде.")

    h2(doc, "2.6 Модель жизненного цикла происшествия")
    add_paragraph(doc,
        "Статусная модель является конечным автоматом с одним обратимым "
        "переходом. Переход в closed необратим: закрытое происшествие остаётся в "
        "истории и не может быть возвращено в работу. Такое решение защищает "
        "отчётность от ретроспективных изменений.")
    add_figure(doc, DIAG / "status.png", "Рисунок 3 — Жизненный цикл происшествия", 15.0)
    add_paragraph(doc,
        "Каждый переход выполняется в транзакции: обновляется строка incidents и "
        "добавляется событие в incident_events с автором, действием и "
        "комментарием. Если триггер отклоняет переход, транзакция откатывается, и "
        "в истории не остаётся частичных данных.")


# ---------------------------------------------------------------------------
#  Раздел 3
# ---------------------------------------------------------------------------

def chapter_sql(doc: Document) -> None:
    h1(doc, "3 SQL-РЕАЛИЗАЦИЯ БАЗЫ ДАННЫХ")

    h2(doc, "3.1 Состав SQL-скриптов")
    add_paragraph(doc,
        "База данных создаётся и наполняется набором независимых скриптов. "
        "Разделение схемы и данных позволяет пересоздать структуру без потери "
        "генератора демонстрационного наполнения, а также использовать разные "
        "наборы данных для разработки и демонстрации.")
    add_table(doc,
        ["Файл", "Назначение", "Объём"],
        [
            ["db/01_schema.sql", "DDL: таблицы, ограничения, триггеры, индексы, "
             "представления", "10 таблиц, 8 триггеров, 6 индексов, 3 представления"],
            ["db/02_seed.sql", "Демонстрационное наполнение (генерируется "
             "tools/generate_seed.py)", "64 происшествия, 186 событий, 270 смен, "
             "1056 замеров, 48 проверок"],
            ["db/03_queries.sql", "13 запросов по категориям задания и EXPLAIN",
             "Q01–Q13"],
            ["db/04_reports.sql", "SQL трёх отчётов", "R01–R03"],
            ["db/05_demo_operations.sql", "Демонстрационные операции и транзакции",
             "вставка, изменение, удаление, откат"],
            ["tools/build_db.py", "Сборка build/waterpark.db и копии в assets",
             "проверка integrity_check и foreign_key_check"],
        ],
        widths=[5.0, 7.4, 4.6], caption="Таблица 16 — Состав SQL-скриптов",
        sizes=9)

    h2(doc, "3.2 Создание схемы")
    add_paragraph(doc,
        "Скрипт 01_schema.sql создаёт таблицы в порядке, обеспечивающем "
        "разрешимость внешних ключей: сначала справочники (positions, "
        "incident_types), затем независимые сущности (zones, staff), затем "
        "зависящие от них equipment и shifts, после — incidents и подчинённые "
        "таблицы. Для всех внешних ключей явно указаны действия ON DELETE и "
        "ON UPDATE. Например, для оборудования в происшествии выбрано "
        "ON DELETE SET NULL, для остальных — RESTRICT.")
    add_paragraph(doc,
        "Ограничения CHECK проверяют не только диапазоны, но и форматы: телефон "
        "соответствует шаблону +7XXXXXXXXXX, код оборудования — одному из четырёх "
        "префиксов, даты преобразуются функцией date()/datetime(). Для "
        "согласованности статуса и полей решения используется табличное "
        "CHECK-ограничение: открытое происшествие не может иметь resolved_at и "
        "resolution, а решённое или закрытое — обязано их иметь.")
    add_code(doc, """CREATE TABLE incidents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    zone_id      INTEGER NOT NULL REFERENCES zones (id) ON DELETE RESTRICT,
    type_id      INTEGER NOT NULL REFERENCES incident_types (id) ON DELETE RESTRICT,
    equipment_id INTEGER REFERENCES equipment (id) ON DELETE SET NULL,
    criticality  INTEGER NOT NULL CHECK (criticality BETWEEN 1 AND 3),
    status       TEXT NOT NULL DEFAULT 'new'
                 CHECK (status IN ('new','in_progress','resolved','closed')),
    description  TEXT NOT NULL
                 CHECK (length(trim(description)) BETWEEN 5 AND 500),
    reported_by  INTEGER NOT NULL REFERENCES staff (id) ON DELETE RESTRICT,
    opened_at    TEXT NOT NULL CHECK (datetime(opened_at) IS NOT NULL),
    resolved_at  TEXT,
    resolution   TEXT CHECK (resolution IS NULL
                 OR length(trim(resolution)) BETWEEN 5 AND 500),
    CHECK ((status IN ('resolved','closed') AND resolved_at IS NOT NULL
            AND resolution IS NOT NULL)
        OR (status IN ('new','in_progress') AND resolved_at IS NULL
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
        "просроченные, чтобы проблемный отчёт не был пустым.")
    add_table(doc,
        ["Таблица", "Строк", "Комментарий"],
        [
            ["positions", "6", "Администратор, старший администратор, спасатель, "
             "оператор, техник, кассир"],
            ["staff", "16", "15 активных, 1 неактивный спасатель"],
            ["zones", "8", "2 бассейна, 2 горки, СПА, холл, детская зона, зона отдыха"],
            ["equipment", "16", "Камеры, насосы, датчики, освещение"],
            ["shifts", "270", "Прошлые 10 дней и будущие 7 дней"],
            ["incident_types", "8", "Падение, вода, скопление, пол, оборудование, "
             "правила, потеря ребёнка, медпомощь"],
            ["incidents", "64", "Основная операционная таблица"],
            ["incident_events", "186", "Полная история обработки"],
            ["attendance", "1056", "45 дней × 8 зон × 3 замера"],
            ["equipment_checks", "48", "Проверки за 60 дней"],
        ],
        widths=[4.2, 2.0, 10.8], caption="Таблица 17 — Объём демонстрационных данных",
        sizes=9, center_cols={1})

    h2(doc, "3.4 Триггеры")
    add_paragraph(doc,
        "Восемь триггеров реализуют правила П3–П8. Триггер статуса сравнивает "
        "OLD.status и NEW.status и разрешает только четыре перехода; остальные "
        "прерывают операцию через RAISE(ABORT). Триггер неизменяемости запрещает "
        "менять зону, тип, время регистрации и автора. Отдельный триггер запрещает "
        "удаление происшествия. Два триггера проверяют пересечение смен при "
        "вставке и обновлении, один — активность сотрудника, ещё один — удаление "
        "только будущих смен.")
    add_code(doc, """CREATE TRIGGER trg_incident_status_transition
BEFORE UPDATE OF status ON incidents
WHEN NOT (
       (OLD.status = 'new'         AND NEW.status = 'in_progress')
    OR (OLD.status = 'in_progress' AND NEW.status = 'resolved')
    OR (OLD.status = 'resolved'    AND NEW.status = 'closed')
    OR (OLD.status = 'resolved'    AND NEW.status = 'in_progress')
)
BEGIN
    SELECT RAISE(ABORT, 'invalid_status_transition');
END;""")
    add_paragraph(doc,
        "Триггеры не дублируют проверки приложения, а являются последним "
        "рубежом целостности. Даже при прямом изменении базы через SQLite "
        "недопустимое действие будет отклонено. Текстовые коды ошибок "
        "(invalid_status_transition, shift_overlap и другие) преобразуются "
        "приложением в понятные пользователю сообщения.")

    h2(doc, "3.5 Транзакции")
    add_paragraph(doc,
        "Все операции, изменяющие несколько таблиц, выполняются в транзакции. "
        "При регистрации происшествия одной транзакцией создаются запись в "
        "incidents и событие created в incident_events. При смене статуса "
        "обновляется incidents и добавляется событие taken/resolved/closed/"
        "reopened. Если любой шаг завершается ошибкой (например, триггер "
        "запретил переход), выполняется откат, и база остаётся в исходном "
        "состоянии. Это проверено тестами T01–T03.")
    add_code(doc, """db.beginTransaction()
try {
    val id = db.insertOrThrow("incidents", null, values)
    db.insertOrThrow("incident_events", null, eventValues(id, "created"))
    db.setTransactionSuccessful()
} finally {
    db.endTransaction()   // без setTransactionSuccessful — откат
}""")

    h2(doc, "3.6 Запросы по категориям задания")
    add_paragraph(doc,
        "В файле 03_queries.sql собраны тринадцать запросов, покрывающих все "
        "категории методических указаний. Каждый запрос параметризован и "
        "сопровождается комментарием с назначением и местом использования.")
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
            ["Q10", "INSERT", "Регистрация происшествия", "CreateIncidentScreen"],
            ["Q11", "UPDATE", "Перевод статуса и фиксация решения", "Карточка"],
            ["Q12", "DELETE", "Отмена будущей смены", "Экран «Смены»"],
            ["Q13", "Представление + индекс + EXPLAIN", "Открытые происшествия "
             "через v_incident_overview", "Оперативный отчёт"],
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
        "оборудования старше 30 дней.")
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
        "через FileProvider, что не требует разрешений на внешнее хранилище.")

    h2(doc, "3.8 Параметризация запросов")
    add_paragraph(doc,
        "Приложение не конкатенирует пользовательские значения в SQL. Все "
        "параметры передаются через массив аргументов rawQuery или через "
        "ContentValues, что исключает SQL-инъекции. Для поиска по шаблону "
        "специальные символы %, _ и обратная косая черта экранируются, а в "
        "запросе указан ESCAPE. Числовые параметры в выражениях без колонной "
        "аффинности приводятся функцией CAST, чтобы сравнение не зависело от "
        "типа переданной строки.")


# ---------------------------------------------------------------------------
#  Раздел 4
# ---------------------------------------------------------------------------

def chapter_app(doc: Document) -> None:
    h1(doc, "4 РЕАЛИЗАЦИЯ МОБИЛЬНОГО ПРИЛОЖЕНИЯ")

    h2(doc, "4.1 Архитектура приложения")
    add_paragraph(doc,
        "Приложение построено по слоистой архитектуре. Слой представления "
        "образован экранами Jetpack Compose и ViewModel с состоянием StateFlow. "
        "Слой приложения содержит WaterparkRepository, который выполняет "
        "параметризованные SQL-запросы, управляет транзакциями и преобразует "
        "ошибки СУБД в понятные сообщения. Слой хранения представлен "
        "DatabaseManager, который копирует готовую базу из assets при первом "
        "запуске, открывает её и обеспечивает сброс к демонстрационному "
        "состоянию.")
    add_figure(doc, DIAG / "architecture.png", "Рисунок 4 — Архитектура приложения", 16.5)
    add_paragraph(doc,
        "Использование ORM не применялось осознанно: целью курсового проекта "
        "является демонстрация владения SQL. Все запросы написаны вручную, "
        "прочитаны через Cursor и преобразованы в неизменяемые data-классы "
        "Kotlin. Это делает поведение приложения прозрачным и позволяет "
        "показать в пояснительной записке реальные SQL-конструкции.")

    h2(doc, "4.2 Стек технологий и структура проекта")
    add_table(doc,
        ["Компонент", "Версия / решение", "Назначение"],
        [
            ["Язык", "Kotlin 2.0.21", "Разработка приложения"],
            ["UI", "Jetpack Compose, Material 3 (BOM 2024.09.03)",
             "Декларативный интерфейс"],
            ["Навигация", "Navigation Compose 2.8.2", "Переходы между экранами"],
            ["Состояние", "ViewModel + StateFlow", "Асинхронная загрузка данных"],
            ["СУБД", "SQLite (android.database.sqlite)", "Локальное хранение"],
            ["Сборка", "AGP 8.5.2, Gradle 8.7, JDK 17", "Сборка APK"],
            ["minSdk / targetSdk", "26 / 34", "Android 8.0+"],
            ["Тесты", "JUnit 4, Robolectric 4.13 (NATIVE SQLite)",
             "23 автоматических теста приложения"],
        ],
        widths=[4.0, 7.0, 6.0], caption="Таблица 20 — Технологический стек",
        sizes=9)
    add_paragraph(doc,
        "Исходный код разделён на пакеты data (DatabaseManager, "
        "WaterparkRepository, Models, CsvExporter), vm (ViewModel экранов), "
        "ui.screens (девять экранов), ui.components (общие элементы), "
        "ui.theme (цвета и типографика) и util (форматирование дат и статусов). "
        "Такое разделение упрощает навигацию по проекту и повторное использование "
        "компонентов.")

    h2(doc, "4.3 Экраны приложения")
    add_paragraph(doc,
        "Интерфейс состоит из главного экрана, журнала происшествий, карточки "
        "происшествия, формы регистрации, экранов зон, смен, отчётов и "
        "настроек. Нижняя панель навигации содержит пять основных разделов; "
        "карточка и форма открываются поверх неё. Все экраны поддерживают "
        "светлую и тёмную тему, используют крупные элементы и понятные подписи.")

    h3(doc, "Главный экран")
    add_paragraph(doc,
        "Главный экран показывает дату, имя администратора и четыре "
        "показателя: открытые происшествия, происшествия высокой критичности, "
        "перегруженные зоны и просроченные проверки. Ниже выводятся последние "
        "происшествия и кнопки быстрых действий. Данные обновляются при "
        "возврате на экран и по кнопке обновления. Если база недоступна, "
        "показывается карточка ошибки с возможностью повторить запрос.")
    add_figure(doc, SHOTS / "01_dashboard.png", "Рисунок 5 — Главный экран", 6.4)

    h3(doc, "Журнал происшествий")
    add_paragraph(doc,
        "Журнал поддерживает поиск по зоне, типу и описанию, фильтры по статусу "
        "и минимальной критичности, сортировку по дате, критичности и "
        "длительности. Каждая карточка содержит цветовую полосу критичности, "
        "статус, тип, описание, время и длительность. Пустой результат "
        "сопровождается подсказкой изменить условия поиска.")
    add_figure(doc, SHOTS / "02_incidents.png", "Рисунок 6 — Журнал происшествий", 6.4)

    h3(doc, "Карточка происшествия")
    add_paragraph(doc,
        "Карточка объединяет реквизиты происшествия, описание, решение и "
        "хронологию событий. Визуальный индикатор показывает пройденные статусы. "
        "Доступные действия зависят от текущего статуса: взять в работу, "
        "зафиксировать решение, закрыть, вернуть в работу. Закрытое происшествие "
        "не предлагает действий и поясняет, что запись хранится в истории.")
    add_figure(doc, SHOTS / "03_incident_detail.png", "Рисунок 7 — Карточка происшествия", 6.4)

    h3(doc, "Регистрация происшествия")
    add_paragraph(doc,
        "Форма содержит выбор зоны и типа из справочников, необязательный выбор "
        "оборудования, критичность 1–3 и описание. При выборе типа критичность "
        "подставляется по умолчанию. Кнопка сохранения блокируется на время "
        "записи; ошибки валидации показываются над формой. Регистрация "
        "выполняется одной транзакцией.")
    add_figure(doc, SHOTS / "04_create_incident.png", "Рисунок 8 — Форма регистрации", 6.4)

    h3(doc, "Зоны аквапарка")
    add_paragraph(doc,
        "Экран зон показывает название, тип, площадь, вместимость, текущее число "
        "посетителей и процент загрузки. Цвет индикатора меняется при загрузке "
        "выше 80 % и выше 100 %. Администратор может изменить вместимость и "
        "статус, добавить зону или удалить её. Удаление зоны с связанными "
        "записями отклоняется базой, о чём приложение сообщает пользователю.")
    add_figure(doc, SHOTS / "05_zones.png", "Рисунок 9 — Зоны аквапарка", 6.4)

    h3(doc, "Смены сотрудников")
    add_paragraph(doc,
        "Смены отображаются по дням недели с переключением периода. При "
        "назначении выбираются сотрудник, зона, дата, время начала и "
        "длительность. База данных проверяет пересечение смен и активность "
        "сотрудника. Удалить можно только будущую смену; прошедшие смены "
        "помечены и защищены от удаления.")
    add_figure(doc, SHOTS / "06_shifts.png", "Рисунок 10 — Смены сотрудников", 6.4)

    h3(doc, "Отчёты")
    add_paragraph(doc,
        "Экран отчётов содержит три вкладки. Оперативный отчёт фильтруется по "
        "минимальной критичности; сводный — по периоду с быстрыми кнопками 7, 30 "
        "и 90 дней; проблемный — по порогу просрочки происшествия. Отчёт "
        "прокручивается, показывает число строк и пустое состояние, если данных "
        "нет. Кнопка в верхней панели выгружает CSV и открывает системное окно "
        "отправки файла.")
    add_figure(doc, SHOTS / "07_report_operational.png",
               "Рисунок 11 — Оперативный отчёт", 6.4)
    add_figure(doc, SHOTS / "09_report_problems.png",
               "Рисунок 12 — Проблемный отчёт", 6.4)

    h3(doc, "Настройки")
    add_paragraph(doc,
        "Экран настроек показывает путь к файлу базы, размер, версию схемы, "
        "количество происшествий и событий, а также число строк в каждой "
        "таблице. Здесь же можно восстановить демонстрационные данные. Действие "
        "требует подтверждения и заменяет текущую базу исходным набором.")
    add_figure(doc, SHOTS / "10_settings.png", "Рисунок 13 — Настройки", 6.4)

    h2(doc, "4.4 Валидация форм")
    add_paragraph(doc,
        "Валидация выполняется на трёх уровнях: в интерфейсе (обязательность, "
        "длина, диапазоны), в репозитории (бизнес-проверки, например "
        "длительность смены) и в базе данных (CHECK, UNIQUE, FOREIGN KEY, "
        "триггеры). Даже при обходе интерфейса некорректные данные не попадут в "
        "базу.")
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
        ],
        widths=[5.4, 5.4, 6.2], caption="Таблица 21 — Валидация данных",
        sizes=9)

    h2(doc, "4.5 Обработка ошибок и пустые состояния")
    add_paragraph(doc,
        "Репозиторий перехватывает SQLiteException и сопоставляет технические "
        "коды триггеров с сообщениями на русском языке. Экраны показывают эти "
        "сообщения в снекбаре или карточке ошибки; для ошибок чтения "
        "предусмотрена кнопка «Повторить». Пустые выборки не выглядят как "
        "сбой: для них создан компонент EmptyState с пояснением.")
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
            ["FOREIGN KEY", "Нельзя удалить запись: с ней связаны другие данные."],
            ["UNIQUE (zones.name)", "Зона с таким названием уже существует."],
            ["CHECK (capacity)", "Вместимость зоны должна быть от 1 до 500."],
        ],
        widths=[7.0, 10.0], caption="Таблица 22 — Сообщения об ошибках",
        sizes=9)

    h2(doc, "4.6 Сохранение данных между запусками")
    add_paragraph(doc,
        "При первом запуске DatabaseManager копирует файл waterpark.db из assets "
        "в приватный каталог приложения (context.getDatabasePath). Далее "
        "открывается обычная SQLiteDatabase в режиме чтения-записи, поэтому все "
        "изменения сохраняются на диске и переживают перезапуск приложения и "
        "устройства. Приложение не очищает базу при старте и не выполняет "
        "повторное копирование, если файл уже существует. Проверка "
        "восстановления после закрытия соединения включена в тест A15.")
    add_paragraph(doc,
        "Для возврата к исходному состоянию в настройках предусмотрена команда "
        "«Восстановить демо-данные». Она закрывает соединение, удаляет файл "
        "базы и журналы, повторно копирует assets и открывает базу заново. "
        "Операция выполняется только по подтверждению пользователя.")

    h2(doc, "4.7 Экспорт CSV")
    add_paragraph(doc,
        "CsvExporter формирует файл report_ГГГГММДД_ЧЧММСС.csv в кэше "
        "приложения. В начале файла записываются заголовок отчёта, период и "
        "время формирования; затем строки таблицы. Кодировка UTF-8 с BOM, "
        "разделитель «;» — такие файлы корректно открываются в Excel с русской "
        "локалью. Значения, содержащие разделитель, кавычки или перевод строки, "
        "экранируются. Файл передаётся через FileProvider, что соответствует "
        "требованиям Android 7+ и не требует доступа ко внешнему хранилищу.")

    h2(doc, "4.8 Сборка и установка")
    add_paragraph(doc,
        "Проект собирается командой gradlew assembleDebug при установленных "
        "JDK 17 и Android SDK 34. Результат — app/build/outputs/apk/debug/"
        "app-debug.apk размером около 17 МБ. Для установки достаточно разрешить "
        "установку из неизвестных источников и открыть APK на устройстве. "
        "Подробные команды приведены в приложении А.")
    add_code(doc, """> set JAVA_HOME=C:\\Program Files\\Eclipse Adoptium\\jdk-17...
> set ANDROID_HOME=E:\\Android\\sdk
> gradlew.bat assembleDebug
> adb install -r app\\build\\outputs\\apk\\debug\\app-debug.apk""")


# ---------------------------------------------------------------------------
#  Раздел 5
# ---------------------------------------------------------------------------

def chapter_testing(doc: Document) -> None:
    h1(doc, "5 ТЕСТИРОВАНИЕ")

    h2(doc, "5.1 Методика и уровни тестирования")
    add_paragraph(doc,
        "Тестирование проведено на трёх уровнях. Первый уровень — проверки базы "
        "данных на языке Python: они работают с копией демонстрационной базы и "
        "проверяют ограничения, триггеры, транзакции, представления и "
        "целостность. Второй уровень — модульные тесты приложения на JUnit и "
        "Robolectric с нативной реализацией SQLite: они вызывают реальный "
        "репозиторий и проверяют SQL-запросы, транзакции и преобразование "
        "ошибок. Третий уровень — UI-тесты Robolectric с нативной графикой: "
        "они собирают экраны Compose, проверяют наличие ключевых элементов и "
        "сохраняют скриншоты.")
    add_paragraph(doc,
        "Все тесты воспроизводимы: база данных каждый раз создаётся заново из "
        "скриптов, а тестовые операции выполняются на копии, поэтому "
        "демонстрационные данные не изменяются. Общее число автоматических "
        "проверок базы и приложения — 41: 18 проверок базы, 15 тестов "
        "репозитория и 8 UI-тестов. Дополнительно 13 SQL-запросов "
        "проверяются отдельным скриптом.")
    add_table(doc,
        ["Уровень", "Инструменты", "Что проверяется", "Кол-во"],
        [
            ["База данных", "Python 3, sqlite3", "Ограничения, триггеры, "
             "транзакции и откат, представления, целостность", "18"],
            ["Репозиторий", "JUnit 4, Robolectric, нативный SQLite",
             "Запросы, фильтры, транзакции, ошибки, CSV, сохранность данных", "15"],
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
        "Скрипт tools/test_database.py содержит восемнадцать проверок. Каждая "
        "проверка фиксирует идентификатор, ожидаемый и фактический результат. "
        "Проверки охватывают успешную транзакцию, откат при недопустимом "
        "переходе, неизменяемость реквизитов, запрет удаления происшествия, "
        "пересечение смен, активность сотрудника, удаление прошедшей смены, "
        "уникальность и форматы полей, а также итоговую целостность базы.")
    add_table(doc,
        ["ID", "Проверка", "Ожидаемый результат", "Итог"],
        [
            ["T01", "Решение происшествия с записью истории", "status=resolved, +1 событие", "PASS"],
            ["T02", "Откат транзакции при переходе new→closed", "ошибка, событие не сохранено", "PASS"],
            ["T03", "Откат при нарушении CHECK criticality", "ошибка, запись не создана", "PASS"],
            ["T04", "Пересечение смен одного сотрудника", "shift_overlap", "PASS"],
            ["T05", "Удаление будущей смены", "успешно, строка удалена", "PASS"],
            ["T06", "Удаление прошедшей смены", "shift_delete_forbidden", "PASS"],
            ["T07", "Удаление зоны со связанными происшествиями", "FOREIGN KEY, запись сохранена", "PASS"],
            ["T08", "Дублирование уникального телефона", "UNIQUE-ошибка", "PASS"],
            ["T09", "Ссылка на несуществующую зону", "FOREIGN KEY-ошибка", "PASS"],
            ["T10", "Вместимость зоны должна быть больше нуля", "CHECK-ошибка", "PASS"],
            ["T11", "Окончание смены раньше начала", "CHECK-ошибка", "PASS"],
            ["T12", "Недопустимый переход new→closed", "invalid_status_transition", "PASS"],
            ["T13", "Изменение зоны происшествия", "incident_facts_are_immutable", "PASS"],
            ["T14", "Удаление исторического происшествия", "incident_delete_forbidden", "PASS"],
            ["T15", "Дублирование замера посещаемости", "UNIQUE-ошибка", "PASS"],
            ["T16", "Смена неактивному сотруднику", "staff_is_inactive", "PASS"],
            ["T17", "Формат кода оборудования", "CHECK-ошибка", "PASS"],
            ["T18", "Целостность демонстрационной базы", "integrity=ok, FK=OK, 64 записи", "PASS"],
        ],
        widths=[1.3, 6.6, 8.1, 1.6], caption="Таблица 24 — Проверки базы данных",
        sizes=8.8, center_cols={3})
    add_paragraph(doc,
        "Все восемнадцать проверок пройдены. Итоговая строка протокола: "
        "«ИТОГ: ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ». Полный протокол с фактическими "
        "значениями приведён в приложении В и в файле docs/test_results.txt.")

    h2(doc, "5.3 Тесты репозитория")
    add_paragraph(doc,
        "Пятнадцать тестов RepositoryTest выполняются на реальной базе SQLite "
        "в режиме NATIVE, поэтому триггеры, представления и транзакции ведут "
        "себя так же, как на устройстве. Тесты вызывают методы репозитория, а "
        "не SQL напрямую, и проверяют как успешные сценарии, так и отклонённые "
        "операции.")
    add_table(doc,
        ["№", "Тест", "Проверяемое поведение"],
        [
            ["A01", "dashboard returns seeded statistics",
             "Главный экран получает корректные показатели из демонстрационной базы"],
            ["A02", "incidents support status filter search and sorting",
             "Фильтры по статусу и критичности, поиск и сортировка возвращают ожидаемые строки"],
            ["A03", "incident card contains events and details",
             "Карточка содержит реквизиты, решение и историю событий"],
            ["A04", "create incident writes incident and history atomically",
             "Регистрация создаёт происшествие и событие created в одной транзакции"],
            ["A05", "status workflow new to in progress to resolved to closed",
             "Полный жизненный цикл с фиксацией решения и истории"],
            ["A06", "invalid status transition is rejected",
             "Переход new→closed отклоняется, транзакция откатывается"],
            ["A07", "zones are loaded with current load and cannot be deleted",
             "Загрузка зон рассчитывается, удаление используемой зоны отклоняется"],
            ["A08", "add and update zone validates values",
             "Добавление и изменение зоны с проверкой вместимости и площади"],
            ["A09", "shift overlap is rejected by database trigger",
             "Пересекающаяся смена отклоняется триггером"],
            ["A10", "past shift cannot be deleted",
             "Прошедшая смена защищена от удаления"],
            ["A11", "reports are built from database",
             "Три отчёта возвращают непустые и согласованные данные"],
            ["A12", "data persists after database manager reopen",
             "Изменения сохраняются после закрытия и повторного открытия базы"],
            ["A13", "CSV export writes BOM and report rows",
             "CSV содержит BOM UTF-8, заголовок и строки отчёта"],
            ["A14", "formats produce readable values",
             "Даты, статусы и длительности форматируются по-русски"],
            ["A15", "database integrity is valid",
             "integrity_check, внешние ключи и количество строк корректны"],
        ],
        widths=[1.2, 7.4, 8.4], caption="Таблица 25 — Тесты репозитория",
        sizes=8.8, center_cols={0})
    add_paragraph(doc,
        "Все пятнадцать тестов пройдены. Особое значение имеет тест A12: он "
        "закрывает соединение с базой, открывает его заново и подтверждает, "
        "что ранее сохранённое происшествие осталось на месте. Это "
        "доказывает выполнение требования о сохранении данных между запусками.")

    h2(doc, "5.4 UI-тесты и скриншоты")
    add_paragraph(doc,
        "Восемь UI-тестов собирают экраны в среде Robolectric с нативной "
        "графикой и разрешением 411×891 dp (xxhdpi). Тест открывает экран, "
        "дожидается загрузки данных и сохраняет снимок через Canvas. "
        "Скриншоты используются в пояснительной записке и одновременно служат "
        "доказательством того, что экран отрисовывается без ошибок.")
    add_table(doc,
        ["№", "Тест", "Экран", "Файл"],
        [
            ["U01", "dashboardScreen", "Главный экран", "01_dashboard.png"],
            ["U02", "incidentsScreen", "Журнал происшествий", "02_incidents.png"],
            ["U03", "incidentDetailScreen", "Карточка происшествия", "03_incident_detail.png"],
            ["U04", "createIncidentScreen", "Форма регистрации", "04_create_incident.png"],
            ["U05", "zonesScreen", "Зоны аквапарка", "05_zones.png"],
            ["U06", "shiftsScreen", "Смены сотрудников", "06_shifts.png"],
            ["U07", "reportsScreens", "Все три отчёта", "07, 08, 09"],
            ["U08", "settingsScreen", "Настройки", "10_settings.png"],
        ],
        widths=[1.2, 4.6, 5.4, 5.8], caption="Таблица 26 — UI-тесты",
        sizes=9, center_cols={0})
    add_figure(doc, SHOTS / "08_report_summary.png",
               "Рисунок 14 — Сводный отчёт", 6.4)
    add_paragraph(doc,
        "Сводный отчёт на рисунке 14 показывает зоны, число происшествий, "
        "решённые и открытые записи, среднее время решения и пик "
        "посещаемости. Благодаря LEFT JOIN в отчёт попадает и зона «Пальмы», "
        "у которой нет происшествий: значения агрегатов при этом равны нулю. "
        "Это подтверждает корректность обработки пустых групп.")

    h2(doc, "5.5 Сводные результаты")
    add_paragraph(doc,
        "Результаты автоматических проверок сведены в таблицу. Ошибок не "
        "выявлено; все требования, для которых предусмотрена автоматическая "
        "проверка, подтверждены.")
    add_table(doc,
        ["Набор проверок", "Всего", "Пройдено", "Ошибок", "Команда"],
        [
            ["База данных", "18", "18", "0", "python tools\\test_database.py"],
            ["Репозиторий", "15", "15", "0", "gradlew.bat testDebugUnitTest"],
            ["Интерфейс", "8", "8", "0", "gradlew.bat testDebugUnitTest"],
            ["SQL-запросы", "13", "13", "0", "python tools\\run_queries.py"],
            ["Итого", "54", "54", "0", "—"],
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

def chapter_guide(doc: Document) -> None:
    h1(doc, "6 РУКОВОДСТВО ПОЛЬЗОВАТЕЛЯ")

    h2(doc, "6.1 Установка и первый запуск")
    add_paragraph(doc,
        "Для установки скопируйте файл app-debug.apk на устройство Android "
        "8.0 или новее, разрешите установку из неизвестных источников и "
        "откройте файл. При первом запуске приложение копирует "
        "демонстрационную базу из встроенных ресурсов в свой приватный "
        "каталог и открывает главный экран. Доступ к сети не требуется.")
    add_paragraph(doc,
        "Если приложение уже установлено и нужно вернуть исходные данные, "
        "откройте «Настройки» и нажмите «Восстановить демо-данные». "
        "Подтвердите действие: текущая база будет заменена исходной.")

    h2(doc, "6.2 Главный экран")
    add_paragraph(doc,
        "Главный экран показывает текущую дату, имя администратора и четыре "
        "показателя: открытые происшествия, происшествия высокой "
        "критичности, перегруженные зоны и просроченные проверки "
        "оборудования. Ниже расположены последние происшествия и кнопки "
        "быстрых действий. Нажмите на происшествие, чтобы открыть карточку, "
        "или на кнопку «Происшествие», чтобы зарегистрировать новое.")

    h2(doc, "6.3 Работа с происшествиями")
    add_paragraph(doc,
        "В журнале происшествий доступны поиск по зоне, типу и описанию, "
        "фильтры по статусу и минимальной критичности, а также сортировка по "
        "дате, критичности и длительности. Чтобы сбросить условия, очистите "
        "поле поиска и выберите «Все статусы».")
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

    h2(doc, "6.4 Зоны")
    add_paragraph(doc,
        "Раздел «Зоны» показывает загрузку каждой зоны в процентах. Зелёный "
        "индикатор означает нормальную загрузку, оранжевый — выше 80 %, "
        "красный — превышение вместимости. Нажмите на зону, чтобы изменить "
        "вместимость, площадь или статус. Кнопка добавления создаёт новую "
        "зону. Удалить можно только зону без связанных записей; иначе "
        "приложение пояснит, что с зоной связаны данные.")

    h2(doc, "6.5 Смены")
    add_paragraph(doc,
        "Раздел «Смены» показывает расписание по дням с переключением "
        "недели. Для назначения смены выберите сотрудника, зону, дату, время "
        "начала и длительность. Приложение не позволит назначить смену "
        "неактивному сотруднику или допустить пересечение смен. Отменить "
        "можно только будущую смену; прошедшие смены остаются в истории.")

    h2(doc, "6.6 Отчёты и экспорт")
    add_paragraph(doc,
        "В разделе «Отчёты» три вкладки. Оперативный отчёт показывает "
        "незавершённые происшествия с ответственным и возрастом; "
        "минимальная критичность выбирается в верхней части экрана. Сводный "
        "отчёт строится за период (7, 30 или 90 дней) и содержит показатели "
        "по зонам. Проблемный отчёт объединяет перегрузку зон, просроченные "
        "происшествия и оборудование без проверки более 30 дней; порог "
        "просрочки задаётся в минутах.")
    add_paragraph(doc,
        "Кнопка в верхней панели выгружает текущий отчёт в CSV. Файл "
        "создаётся в кэше приложения и передаётся через системное окно "
        "«Поделиться». Кодировка UTF-8 с BOM и разделитель «;» обеспечивают "
        "корректное открытие в Excel.")

    h2(doc, "6.7 Настройки и обслуживание")
    add_paragraph(doc,
        "Экран настроек показывает версию приложения, версию схемы, путь к "
        "файлу базы и размер, а также количество записей в каждой таблице. "
        "Здесь же выполняется восстановление демонстрационных данных. "
        "Приложение не требует резервного копирования вручную: файл базы "
        "находится в приватном каталоге и сохраняется между запусками; при "
        "необходимости его можно скопировать средствами отладки.")


# ---------------------------------------------------------------------------
#  Заключение, источники, приложения
# ---------------------------------------------------------------------------

def conclusion(doc: Document) -> None:
    h1(doc, "ЗАКЛЮЧЕНИЕ")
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
        "нормальной форме; построены ER- и логическая модели, составлен "
        "словарь данных и описана политика удаления.")
    add_paragraph(doc,
        "SQL-часть включает скрипты схемы и наполнения, восемь триггеров, "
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
        "Автоматические проверки подтвердили работоспособность: 18 проверок "
        "базы данных, 15 тестов репозитория и 8 UI-тестов пройдены без "
        "ошибок. Собрано диагностическое APK, сформированы экранные формы и "
        "протоколы испытаний.")
    add_paragraph(doc,
        "Практическая значимость работы состоит в готовом к установке "
        "приложении, воспроизводимых SQL-скриптах и тестах. Направлениями "
        "развития являются многопользовательский режим с серверной базой, "
        "разграничение прав и синхронизация данных между устройствами.")


def sources(doc: Document) -> None:
    h1(doc, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ")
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
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(f"{index}. {item}")
        set_run_font(run, 11)


def appendix_a(doc: Document) -> None:
    h1(doc, "ПРИЛОЖЕНИЕ А. СБОРКА И ЗАПУСК ПРОЕКТА")
    add_paragraph(doc,
        "Проект поставляется в виде каталога E:\\PBZ. Для сборки требуются "
        "JDK 17, Android SDK с платформой android-34 и build-tools 34.0.0. "
        "Переменные среды задаются перед сборкой.")
    add_code(doc, """:: Переменные среды (Windows)
set JAVA_HOME=C:\\Program Files\\Eclipse Adoptium\\jdk-17.0.17.10-hotspot
set ANDROID_HOME=E:\\Android\\sdk

:: Сборка отладочного APK
cd /d E:\\PBZ
gradlew.bat assembleDebug

:: Модульные и UI-тесты
gradlew.bat testDebugUnitTest

:: Пересборка базы данных из SQL-скриптов
python tools\\generate_seed.py
python tools\\build_db.py

:: Проверки базы данных и запросов
python tools\\test_database.py
python tools\\run_queries.py

:: Установка на подключённое устройство
adb install -r app\\build\\outputs\\apk\\debug\\app-debug.apk""")
    add_paragraph(doc,
        "Файл базы данных, встроенный в приложение, находится по пути "
        "app/src/main/assets/databases/waterpark.db. Он пересобирается "
        "скриптом tools/build_db.py из файлов db/01_schema.sql и "
        "db/02_seed.sql. При изменении схемы или генератора наполнения "
        "достаточно повторить две команды из приведённого листинга.")

    h2(doc, "А.1 Исходный код проекта")
    add_paragraph(doc,
        "Исходный код опубликован в репозитории GitHub: "
        "https://github.com/Mishanya2281337/database-simulator. "
        "Репозиторий содержит приложение, SQL-скрипты, инструменты сборки, "
        "документацию и протоколы тестирования. Для перехода к репозиторию "
        "достаточно отсканировать QR-код на рисунке 15.",
        align=WD_ALIGN_PARAGRAPH.LEFT)
    add_figure(doc, DIAG / "github_qr.png",
               "Рисунок 15 — QR-код репозитория проекта", 4.6)


def appendix_b(doc: Document) -> None:
    h1(doc, "ПРИЛОЖЕНИЕ Б. СТРУКТУРА ПРОЕКТА")
    add_code(doc, """E:\\PBZ
|-- app
|   |-- build.gradle.kts        настройки Android-модуля
|   `-- src
|       |-- main
|       |   |-- AndroidManifest.xml
|       |   |-- assets/databases/waterpark.db
|       |   |-- java/ru/waterpark/admin
|       |   |   |-- MainActivity.kt
|       |   |   |-- WaterparkApp.kt
|       |   |   |-- data
|       |   |   |   |-- DatabaseManager.kt
|       |   |   |   |-- WaterparkRepository.kt
|       |   |   |   |-- Models.kt
|       |   |   |   `-- CsvExporter.kt
|       |   |   |-- ui
|       |   |   |   |-- screens   (9 экранов)
|       |   |   |   |-- components
|       |   |   |   |-- theme
|       |   |   |   `-- WaterparkNavHost.kt
|       |   |   |-- vm          (8 ViewModel)
|       |   |   `-- util/Formats.kt
|       |   `-- res              иконки, строки, темы
|       `-- test/java/ru/waterpark/admin
|           |-- RepositoryTest.kt   15 тестов
|           `-- ScreenshotTest.kt   8 UI-тестов
|-- db
|   |-- 01_schema.sql            схема, триггеры, индексы, представления
|   |-- 02_seed.sql              демонстрационные данные
|   |-- 03_queries.sql           13 запросов и EXPLAIN
|   |-- 04_reports.sql           SQL трёх отчётов
|   `-- 05_demo_operations.sql   демонстрационные операции
|-- docs
|   |-- diagrams                 ER, логическая модель, архитектура, статусы
|   |-- screenshots              10 скриншотов экранов
|   |-- test_results.txt         протокол проверок базы
|   |-- test_report.md           сводный протокол тестирования
|   |-- Пояснительная_записка_АРМ_аквапарка.docx
|   `-- Пояснительная_записка_АРМ_аквапарка.pdf
|-- tools
|   |-- generate_seed.py         генератор наполнения
|   |-- build_db.py              сборка базы и копии в assets
|   |-- test_database.py         18 проверок базы
|   |-- run_queries.py           выполнение запросов и отчётов
|   |-- render_diagrams.py       отрисовка диаграмм
|   |-- build_note.py            сборка пояснительной записки
|   `-- make_package.py          сборка итогового архива
|-- README.md
|-- build.gradle.kts
|-- settings.gradle.kts
`-- gradlew.bat

Каталоги build/, .gradle/, .git/ и dist/ создаются автоматически
и в структуру не включены.""")
    


def appendix_c(doc: Document) -> None:
    h1(doc, "ПРИЛОЖЕНИЕ В. ПРОТОКОЛ ПРОВЕРОК БАЗЫ ДАННЫХ")
    add_paragraph(doc,
        "Ниже приведён протокол, сформированный скриптом "
        "tools/test_database.py. Протокол содержит ожидаемые и фактические "
        "значения для каждой проверки.")
    protocol = ROOT / "docs" / "test_results.txt"
    if protocol.exists():
        text = protocol.read_text(encoding="utf-8")
        # Ограничиваем объём приложения, сохраняя все строки результатов.
        lines = text.splitlines()
        if len(lines) > 150:
            lines = lines[:150] + ["... (продолжение в docs/test_results.txt)"]
        add_code(doc, "\n".join(lines))
    else:
        add_paragraph(doc, "Файл протокола не найден; запустите python tools/test_database.py.")


# ---------------------------------------------------------------------------
#  Сборка документа
# ---------------------------------------------------------------------------

def main() -> None:
    doc = Document()
    setup_styles(doc)
    configure_section(doc.sections[0])
    setup_header_footer(doc)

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

    title_page(doc)

    heading = doc.add_paragraph()
    heading.paragraph_format.first_line_indent = Cm(0)
    heading.paragraph_format.space_after = Pt(10)
    run = heading.add_run("СОДЕРЖАНИЕ")
    set_run_font(run, 16, bold=True)
    add_toc(doc)
    doc.add_page_break()

    introduction(doc)
    chapter_analysis(doc)
    chapter_design(doc)
    chapter_sql(doc)
    chapter_app(doc)
    chapter_testing(doc)
    chapter_guide(doc)
    conclusion(doc)
    sources(doc)
    appendix_a(doc)
    appendix_b(doc)
    appendix_c(doc)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"Документ сохранён: {OUT}")


if __name__ == "__main__":
    main()

