from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from docx.oxml import parse_xml
from docx.oxml.ns import qn

GOST_DIR = Path(__file__).resolve().parent / "gost"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = "{%s}" % W_NS

CIPHER = "КП.ИИ-28.240162-03 81-00"
TOPIC = "АРМ администратора аквапарка"
AUTHOR = "Клименко М.С."
SUPERVISOR = "Якимук А.В."

STYLE_MAP = {
    "ab": "GostHeader",
    "ac": "GostHeaderChar",
    "ad": "GostPageNumber",
    "af1": "GostFooter",
    "af2": "GostFooterChar",
    "af5": "GostFrame",
    "af6": "GostFrameChar",
    "af7": "GostFrameBig",
    "af8": "GostFrameBigChar",
    "af9": "GostFrameStr",
    "afa": "GostFrameStrChar",
    "afb": "GostFramePageNum",
    "afc": "GostFramePageNumChar",
    "12": "GostFrame1",
    "13": "GostFrame1Char",
    "31": "GostHeading3Frame",
    "32": "GostHeading3FrameChar",
    "a7": "GostBodyText",
    "a8": "GostBodyTextChar",
}

TEXT_REPLACEMENTS = {
    "КР.ИИ28.240162 – 01 81 00": CIPHER,
    "Каневега К.А.": AUTHOR,
    "Клименко К.А.": AUTHOR,
    "Козинский А.А": SUPERVISOR,
    "Козинский А.А.": SUPERVISOR,
    "АРМ специалиста по анализу местообитаний птиц в приаэродромной территории": TOPIC,
}


def _load(name: str):
    return parse_xml((GOST_DIR / name).read_bytes())


def register_gost_styles(doc) -> None:
    container = doc.styles.element
    existing = {
        s.get(qn("w:styleId")) for s in container.findall(qn("w:style"))
    }
    root = _load("styles.xml")
    for style in root.findall(qn("w:style")):
        old_id = style.get(qn("w:styleId"))
        new_id = STYLE_MAP.get(old_id, old_id)
        if new_id in existing:
            continue
        style.set(qn("w:styleId"), new_id)
        name = style.find(qn("w:name"))
        if name is not None:
            name.set(qn("w:val"), "ГОСТ " + (name.get(qn("w:val")) or new_id))
        for tag in ("basedOn", "next", "link"):
            ref = style.find(qn("w:" + tag))
            if ref is None:
                continue
            val = ref.get(qn("w:val"))
            if val in STYLE_MAP:
                ref.set(qn("w:val"), STYLE_MAP[val])
        style.attrib.pop(qn("w:default"), None)
        container.append(style)
        existing.add(new_id)


def _direct_text(paragraph) -> str:
    parts = []
    for run in paragraph.findall(qn("w:r")):
        for node in run:
            if node.tag == qn("w:t"):
                parts.append(node.text or "")
            elif node.tag == qn("w:tab"):
                parts.append("\t")
    return "".join(parts)


def _inside_textbox(paragraph) -> bool:
    parent = paragraph.getparent()
    while parent is not None:
        if parent.tag == qn("w:txbxContent"):
            return True
        parent = parent.getparent()
    return False


def _set_paragraph_text(paragraph, text: str) -> None:
    p_pr = paragraph.find(qn("w:pPr"))
    first_run = paragraph.find(qn("w:r"))
    r_pr = None
    if first_run is not None:
        existing = first_run.find(qn("w:rPr"))
        if existing is not None:
            r_pr = deepcopy(existing)
    for child in list(paragraph):
        if child is not p_pr:
            paragraph.remove(child)
    run = paragraph.makeelement(qn("w:r"), {})
    if r_pr is not None:
        run.append(r_pr)
    t = run.makeelement(qn("w:t"), {})
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    run.append(t)
    paragraph.append(run)


def _set_paragraph_field(paragraph, instr: str, placeholder: str) -> None:
    p_pr = paragraph.find(qn("w:pPr"))
    first_run = paragraph.find(qn("w:r"))
    r_pr = None
    if first_run is not None:
        existing = first_run.find(qn("w:rPr"))
        if existing is not None:
            r_pr = deepcopy(existing)
    for child in list(paragraph):
        if child is not p_pr:
            paragraph.remove(child)

    def add_run(child):
        run = paragraph.makeelement(qn("w:r"), {})
        if r_pr is not None:
            run.append(deepcopy(r_pr))
        run.append(child)
        paragraph.append(run)

    begin = paragraph.makeelement(qn("w:fldChar"), {})
    begin.set(qn("w:fldCharType"), "begin")
    add_run(begin)
    instr_el = paragraph.makeelement(qn("w:instrText"), {})
    instr_el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    instr_el.text = instr
    add_run(instr_el)
    separate = paragraph.makeelement(qn("w:fldChar"), {})
    separate.set(qn("w:fldCharType"), "separate")
    add_run(separate)
    result = paragraph.makeelement(qn("w:t"), {})
    result.text = placeholder
    add_run(result)
    end = paragraph.makeelement(qn("w:fldChar"), {})
    end.set(qn("w:fldCharType"), "end")
    add_run(end)


def _patch_part(root, *, full_stamp: bool = False) -> None:
    """Подставляет данные проекта в текст надписей и полей колонтитулов."""
    for p_style in root.iter(qn("w:pStyle")):
        val = p_style.get(qn("w:val"))
        if val in STYLE_MAP:
            p_style.set(qn("w:val"), STYLE_MAP[val])
    for r_style in root.iter(qn("w:rStyle")):
        val = r_style.get(qn("w:val"))
        if val in STYLE_MAP:
            r_style.set(qn("w:val"), STYLE_MAP[val])
    # В исходном шаблоне штампов часть текста окрашена в красный цвет
    # (как в w:color, так и в DrawingML a:srgbClr). Для пояснительной
    # записки все надписи должны быть чёрными.
    for color in root.iter(qn("w:color")):
        color.set(qn("w:val"), "000000")
    for element in root.iter():
        for attr_name, attr_value in list(element.attrib.items()):
            if attr_value.upper() in ("FF0000", "FE0000", "F00"):
                element.set(attr_name, "000000")

    for paragraph in list(root.iter(qn("w:p"))):
        text = _direct_text(paragraph)
        stripped = text.strip()
        if not stripped:
            continue
        if full_stamp and _inside_textbox(paragraph):
            if stripped == "1":
                _set_paragraph_field(paragraph, " PAGE ", "2")
                continue
            if stripped == "20":
                _set_paragraph_field(paragraph, " NUMPAGES ", "56")
                continue
        replacement = TEXT_REPLACEMENTS.get(text) or TEXT_REPLACEMENTS.get(stripped)
        if replacement is not None:
            _set_paragraph_text(paragraph, replacement)


def _header(name: str, *, full_stamp: bool = False):
    root = _load(name)
    _patch_part(root, full_stamp=full_stamp)
    return root


_NEXT_DRAWING_ID = [1000]


def _inject(part, root) -> None:
    element = part._element
    for child in list(element):
        element.remove(child)
    for child in list(root):
        element.append(deepcopy(child))
    for doc_pr in element.iter(qn("wp:docPr")):
        _NEXT_DRAWING_ID[0] += 1
        doc_pr.set("id", str(_NEXT_DRAWING_ID[0]))
    for c_nv_pr in element.iter(qn("wp:cNvPr")):
        _NEXT_DRAWING_ID[0] += 1
        c_nv_pr.set("id", str(_NEXT_DRAWING_ID[0]))


def _clear(part) -> None:
    element = part._element
    for child in list(element):
        element.remove(child)
    element.append(element.makeelement(qn("w:p"), {}))


def _apply(section, header_name: str, footer_name: str, *,
           first: bool = False, full_stamp: bool = False) -> None:
    header = section.first_page_header if first else section.header
    footer = section.first_page_footer if first else section.footer
    header.is_linked_to_previous = False
    _inject(header, _header(header_name))
    footer.is_linked_to_previous = False
    _inject(footer, _header(footer_name, full_stamp=full_stamp))


def _plain_page_footer(section) -> None:
    """Лист без рамки и штампа с номером страницы в правом нижнем углу."""
    section.different_first_page_header_footer = False
    header = section.header
    header.is_linked_to_previous = False
    _clear(header)

    footer = section.footer
    footer.is_linked_to_previous = False
    element = footer._element
    for child in list(element):
        element.remove(child)

    p = element.makeelement(qn("w:p"), {})
    p_pr = p.makeelement(qn("w:pPr"), {})
    spacing = p.makeelement(qn("w:spacing"), {
        qn("w:before"): "0",
        qn("w:after"): "0",
        qn("w:line"): "240",
        qn("w:lineRule"): "auto",
    })
    jc = p.makeelement(qn("w:jc"), {qn("w:val"): "right"})
    p_pr.append(spacing)
    p_pr.append(jc)
    p.append(p_pr)

    def add_run(child):
        run = p.makeelement(qn("w:r"), {})
        r_pr = run.makeelement(qn("w:rPr"), {})
        r_fonts = run.makeelement(qn("w:rFonts"), {
            qn("w:ascii"): "Times New Roman",
            qn("w:hAnsi"): "Times New Roman",
            qn("w:eastAsia"): "Times New Roman",
            qn("w:cs"): "Times New Roman",
        })
        color = run.makeelement(qn("w:color"), {qn("w:val"): "000000"})
        sz = run.makeelement(qn("w:sz"), {qn("w:val"): "26"})
        sz_cs = run.makeelement(qn("w:szCs"), {qn("w:val"): "26"})
        r_pr.append(r_fonts)
        r_pr.append(color)
        r_pr.append(sz)
        r_pr.append(sz_cs)
        run.append(r_pr)
        run.append(child)
        p.append(run)

    begin = p.makeelement(qn("w:fldChar"), {})
    begin.set(qn("w:fldCharType"), "begin")
    add_run(begin)
    instr = p.makeelement(qn("w:instrText"), {
        "{http://www.w3.org/XML/1998/namespace}space": "preserve"
    })
    instr.text = " PAGE "
    add_run(instr)
    separate = p.makeelement(qn("w:fldChar"), {})
    separate.set(qn("w:fldCharType"), "separate")
    add_run(separate)
    placeholder = p.makeelement(qn("w:t"), {})
    placeholder.text = "2"
    add_run(placeholder)
    end = p.makeelement(qn("w:fldChar"), {})
    end.set(qn("w:fldCharType"), "end")
    add_run(end)
    element.append(p)


def _apply_plain(section) -> None:
    _plain_page_footer(section)


def _appendix_header():
    """Верхний колонтитул приложений по образцу: шифр по центру, номер справа."""
    xml = f'''<w:hdr xmlns:w="{W_NS}">
      <w:p>
        <w:pPr>
          <w:tabs>
            <w:tab w:val="center" w:pos="4961"/>
            <w:tab w:val="right" w:pos="9923"/>
          </w:tabs>
          <w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>
        </w:pPr>
        <w:r>
          <w:rPr>
            <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"
                      w:eastAsia="Times New Roman" w:cs="Times New Roman"/>
            <w:b/><w:sz w:val="26"/><w:szCs w:val="26"/>
          </w:rPr>
          <w:tab/><w:t>{CIPHER}</w:t>
        </w:r>
        <w:r><w:tab/></w:r>
        <w:r>
          <w:rPr>
            <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"
                      w:eastAsia="Times New Roman" w:cs="Times New Roman"/>
            <w:sz w:val="26"/><w:szCs w:val="26"/>
          </w:rPr>
          <w:fldChar w:fldCharType="begin"/>
        </w:r>
        <w:r>
          <w:rPr>
            <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"
                      w:eastAsia="Times New Roman" w:cs="Times New Roman"/>
            <w:sz w:val="26"/><w:szCs w:val="26"/>
          </w:rPr>
          <w:instrText xml:space="preserve"> PAGE </w:instrText>
        </w:r>
        <w:r>
          <w:rPr>
            <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"
                      w:eastAsia="Times New Roman" w:cs="Times New Roman"/>
            <w:sz w:val="26"/><w:szCs w:val="26"/>
          </w:rPr>
          <w:fldChar w:fldCharType="separate"/>
        </w:r>
        <w:r>
          <w:rPr>
            <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"
                      w:eastAsia="Times New Roman" w:cs="Times New Roman"/>
            <w:sz w:val="26"/><w:szCs w:val="26"/>
          </w:rPr>
          <w:t>2</w:t>
        </w:r>
        <w:r>
          <w:rPr>
            <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"
                      w:eastAsia="Times New Roman" w:cs="Times New Roman"/>
            <w:sz w:val="26"/><w:szCs w:val="26"/>
          </w:rPr>
          <w:fldChar w:fldCharType="end"/>
        </w:r>
      </w:p>
    </w:hdr>'''
    return parse_xml(xml.encode("utf-8"))


def _apply_appendix_header(section) -> None:
    section.different_first_page_header_footer = True
    first_header = section.first_page_header
    first_header.is_linked_to_previous = False
    _clear(first_header)
    first_footer = section.first_page_footer
    first_footer.is_linked_to_previous = False
    _clear(first_footer)
    header = section.header
    header.is_linked_to_previous = False
    _inject(header, _appendix_header())
    footer = section.footer
    footer.is_linked_to_previous = False
    _clear(footer)


def _title_frame_header():
    """Рамка титульного листа таблицей в верхнем колонтитуле, как в образце."""
    xml = f'''<w:hdr xmlns:w="{W_NS}">
      <w:tbl>
        <w:tblPr>
          <w:tblW w:w="0" w:type="auto"/>
          <w:tblInd w:w="108" w:type="dxa"/>
          <w:tblBorders>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>
            <w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>
            <w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>
            <w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>
          </w:tblBorders>
          <w:tblLayout w:type="fixed"/>
          <w:tblLook w:val="0000" w:firstRow="0" w:lastRow="0" w:firstColumn="0"
                     w:lastColumn="0" w:noHBand="0" w:noVBand="0"/>
        </w:tblPr>
        <w:tblGrid><w:gridCol w:w="10490"/></w:tblGrid>
        <w:tr>
          <w:trPr><w:trHeight w:hRule="exact" w:val="16273"/></w:trPr>
          <w:tc>
            <w:tcPr>
              <w:tcW w:w="10490" w:type="dxa"/>
              <w:tcBorders>
                <w:top w:val="single" w:sz="12" w:space="0" w:color="auto"/>
                <w:left w:val="single" w:sz="12" w:space="0" w:color="auto"/>
                <w:bottom w:val="single" w:sz="12" w:space="0" w:color="auto"/>
                <w:right w:val="single" w:sz="12" w:space="0" w:color="auto"/>
              </w:tcBorders>
            </w:tcPr>
            <w:p/>
          </w:tc>
        </w:tr>
      </w:tbl>
      <w:p/>
    </w:hdr>'''
    return parse_xml(xml.encode("utf-8"))


def setup_gost_headers(doc) -> None:
    register_gost_styles(doc)
    (
        title_section,
        review_section,
        assignment1_section,
        assignment2_section,
        toc_section,
        body_section,
        appendix_a_section,
        appendix_b_section,
    ) = doc.sections[:8]

    # Рамка титульного листа задаётся таблицей в верхнем колонтитуле
    # (см. tools/gost_frame.py), поэтому pgBorders не используется.
    for section in doc.sections:
        sect_pr = section._sectPr
        for old in sect_pr.findall(qn("w:pgBorders")):
            sect_pr.remove(old)

    # Титульный лист: рамка таблицей в верхнем колонтитуле (как в образце),
    # нижний колонтитул пустой.
    title_section.different_first_page_header_footer = False
    title_section.header.is_linked_to_previous = False
    _inject(title_section.header, _title_frame_header())
    title_section.footer.is_linked_to_previous = False
    _clear(title_section.footer)

    # Рецензия: без рамки, номер страницы в правом нижнем углу.
    _apply_plain(review_section)

    # Бланк задания: без рамки, колонтитулов и нумерации.
    for assignment_section in (assignment1_section, assignment2_section):
        assignment_section.different_first_page_header_footer = False
        assignment_section.header.is_linked_to_previous = False
        _clear(assignment_section.header)
        assignment_section.footer.is_linked_to_previous = False
        _clear(assignment_section.footer)

    # Содержание: рамка 20-5-5-5 с полной основной надписью (форма 2).
    toc_section.different_first_page_header_footer = False
    _apply(toc_section, "header9.xml", "footer7.xml", full_stamp=True)

    # Основная часть: рамка 20-5-5-5 с упрощённой основной надписью (форма 2а).
    body_section.different_first_page_header_footer = False
    _apply(body_section, "header6.xml", "footer4.xml")

    # Приложения А и Б: без рамки/штампа, верхний колонтитул по образцу.
    _apply_appendix_header(appendix_a_section)
    _apply_appendix_header(appendix_b_section)
