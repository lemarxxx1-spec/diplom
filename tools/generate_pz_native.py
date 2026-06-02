# -*- coding: utf-8 -*-
"""Сборка полной ПЗ в .docx без python-docx. Запуск: python tools/generate_pz_native.py"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.generate_pz import OUT_DOCX, build_document  # noqa: E402

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
TWIP_CM = 567


class NativeDocx:
    def __init__(self) -> None:
        self._parts: list[str] = []
        self._images: list[tuple[str, bytes, str]] = []
        self._img_idx = 0

    def _p(
        self,
        text: str,
        *,
        bold: bool = False,
        center: bool = False,
        indent: bool = True,
        size: int = 28,
        font: str = "Times New Roman",
    ) -> None:
        jc = "center" if center else "both"
        ind = f'<w:ind w:firstLine="{int(1.25 * TWIP_CM)}"/>' if indent and not center else ""
        b = "<w:b/>" if bold else ""
        self._parts.append(
            f'<w:p><w:pPr><w:jc w:val="{jc}"/>'
            f'<w:spacing w:line="360" w:lineRule="auto"/>{ind}</w:pPr>'
            f'<w:r><w:rPr>{b}<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>'
            f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>'
            f"<w:t xml:space=\"preserve\">{escape(text)}</w:t></w:r></w:p>"
        )

    def heading(self, text: str, level: int = 1) -> None:
        sz = 32 if level == 1 else 28
        self._p(text, bold=True, indent=False, size=sz)

    def page_break(self) -> None:
        self._parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def table(self, headers: list[str], rows: list[list[str]]) -> None:
        cols = len(headers)
        grid = "".join(f'<w:gridCol w:w="{4000 // max(cols, 1)}"/>' for _ in range(cols))

        def row_xml(cells: list[str], header: bool = False) -> str:
            tr = []
            for cell in cells:
                b = "<w:b/>" if header else ""
                tr.append(
                    f"<w:tc><w:tcPr><w:tcW w:w=\"2000\" w:type=\"dxa\"/></w:tcPr>"
                    f"<w:p><w:r><w:rPr>{b}<w:rFonts w:ascii=\"Times New Roman\"/>"
                    f"<w:sz w:val=\"24\"/></w:rPr><w:t>{escape(cell)}</w:t></w:r></w:p></w:tc>"
                )
            return "<w:tr>" + "".join(tr) + "</w:tr>"

        body = row_xml(headers, True) + "".join(row_xml(r) for r in rows)
        self._parts.append(
            f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>'
            f'<w:top w:val="single" w:sz="4"/><w:left w:val="single" w:sz="4"/>'
            f'<w:bottom w:val="single" w:sz="4"/><w:right w:val="single" w:sz="4"/>'
            f'<w:insideH w:val="single" w:sz="4"/><w:insideV w:val="single" w:sz="4"/>'
            f"</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{body}</w:tbl>"
        )
        self._parts.append("<w:p/>")

    def code(self, caption: str, no: int, code: str) -> None:
        self._p(f"Листинг {no} – {caption}", center=True, indent=False)
        for line in code.strip().splitlines():
            self._p(line or " ", indent=False, font="Courier New", size=22)

    def image(self, path: Path, caption: str, fig_no: int) -> None:
        if not path.exists():
            self._p(f"[Рисунок {fig_no}: {path.name}]", center=True, indent=False)
            return
        self._img_idx += 1
        name = f"image{self._img_idx}.png"
        data = path.read_bytes()
        self._images.append((name, data, "image/png"))
        rid = f"rId{100 + self._img_idx}"
        cx, cy = 5486400, 3200400
        self._parts.append(
            f'<w:p><w:r><w:drawing><wp:inline xmlns:wp="{WP_NS}">'
            f"<wp:extent cx=\"{cx}\" cy=\"{cy}\"/>"
            f'<wp:docPr id="{self._img_idx}" name="{name}"/>'
            f'<a:graphic xmlns:a="{A_NS}"><a:graphicData uri="{PIC_NS}">'
            f'<pic:pic xmlns:pic="{PIC_NS}"><pic:nvPicPr>'
            f'<pic:cNvPr id="0" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}" xmlns:r="{R_NS}"/>'
            f'<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/>'
            f"</a:xfrm><a:prstGeom prst=\"rect\"/></pic:spPr></pic:pic>"
            f"</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
        )
        self._p(f"Рисунок {fig_no} – {caption}", center=True, indent=False)

    def build_xml(self) -> str:
        sect = (
            f"<w:sectPr><w:pgSz w:w=\"11906\" w:h=\"16838\"/>"
            f"<w:pgMar w:top=\"1134\" w:right=\"850\" w:bottom=\"1134\" w:left=\"1701\" "
            f"w:header=\"709\" w:footer=\"709\" w:gutter=\"0\"/>"
            f"</w:sectPr>"
        )
        return (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" '
            f'xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
            f"<w:body>{''.join(self._parts)}{sect}</w:body></w:document>"
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        content_types = [
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
            '<Default Extension="xml" ContentType="application/xml"/>',
            '<Default Extension="png" ContentType="image/png"/>',
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>',
        ]
        doc_rels = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
        ]
        word_rels = []
        for i, (name, _, mime) in enumerate(self._images, start=1):
            rid = f"rId{100 + i}"
            word_rels.append(
                f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                f'Target="media/{name}"/>'
            )
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(
                "[Content_Types].xml",
                f'<?xml version="1.0" encoding="UTF-8"?>'
                f'<Types xmlns="{CT_NS}">{"".join(content_types)}</Types>',
            )
            z.writestr(
                "_rels/.rels",
                f'<?xml version="1.0" encoding="UTF-8"?>'
                f'<Relationships xmlns="{REL_NS}">{"".join(doc_rels)}</Relationships>',
            )
            if word_rels:
                z.writestr(
                    "word/_rels/document.xml.rels",
                    f'<?xml version="1.0" encoding="UTF-8"?>'
                    f'<Relationships xmlns="{REL_NS}">{"".join(word_rels)}</Relationships>',
                )
            z.writestr("word/document.xml", self.build_xml().encode("utf-8"))
            for name, data, _ in self._images:
                z.writestr(f"word/media/{name}", data)


class _NativeWrap:
    def __init__(self, native: NativeDocx) -> None:
        self._n = native

    def add_page_break(self) -> None:
        self._n.page_break()


def main() -> None:
    native = NativeDocx()
    build_document(_NativeWrap(native))
    native.save(OUT_DOCX)
    print(f"OK: {OUT_DOCX}")


if __name__ == "__main__":
    main()
