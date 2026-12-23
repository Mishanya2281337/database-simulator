from __future__ import annotations

import sys
import zipfile
from pathlib import Path

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TOC_NAMES = {"toc 1", "toc 2", "toc 3"}


def patch(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as source:
        names = source.namelist()
        parts = {name: source.read(name) for name in names}

    styles = etree.fromstring(parts["word/styles.xml"])
    changed: list[str] = []
    for style in styles.iter(W + "style"):
        name = style.find(W + "name")
        if name is None or name.get(W + "val") not in TOC_NAMES:
            continue
        for tag in ("autoRedefine",):
            for element in list(style.findall(W + tag)):
                style.remove(element)
        style.attrib.pop(W + "customStyle", None)
        p_pr = style.find(W + "pPr")
        if p_pr is None:
            p_pr = etree.SubElement(style, W + "pPr")
        spacing = p_pr.find(W + "spacing")
        if spacing is None:
            spacing = etree.SubElement(p_pr, W + "spacing")
        spacing.set(W + "before", "0")
        # Содержание должно умещаться на двух листах: межстрочный 1,2,
        # без дополнительных интервалов после строк.
        spacing.set(W + "after", "0")
        spacing.set(W + "line", "288")
        spacing.set(W + "lineRule", "auto")
        changed.append(name.get(W + "val"))

    parts["word/styles.xml"] = etree.tostring(
        styles, xml_declaration=True, encoding="UTF-8", standalone=True
    )

    settings = etree.fromstring(parts["word/settings.xml"])
    for element in list(settings.findall(W + "updateFields")):
        settings.remove(element)
    parts["word/settings.xml"] = etree.tostring(
        settings, xml_declaration=True, encoding="UTF-8", standalone=True
    )

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target:
        for name in names:
            target.writestr(name, parts[name])
    return changed


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: patch_toc_styles.py <docx>")
    path = Path(sys.argv[1])
    changed = patch(path)
    print("patched TOC styles:", ", ".join(changed) if changed else "none")


if __name__ == "__main__":
    main()
