from html import escape
import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFError, TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate


class FontUnavailable(ValueError):
    pass


def find_font(data: dict) -> str:
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    candidates = (
        windows / "msyh.ttc",
        windows / "Deng.ttf",
        windows / "simsun.ttc",
        Path("/System/Library/Fonts/STHeiti Medium.ttc"),
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/System/Library/Fonts/Supplemental/Songti.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
        Path("/usr/share/fonts/truetype/noto/NotoSansSC-Regular.ttf"),
    )
    labels = [data[key] for key in ("title", "group", "period")]
    labels.append(data.get("overview", ""))
    for section in data["sections"]:
        labels.append(section["heading"])
        for item in section["items"]:
            labels.extend((item["title"], item["body"]))
            labels.extend(link["label"] for link in item.get("links", []))
    characters = {ord(char) for label in labels for char in label if not char.isspace()}

    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            font = TTFont("DigestText", str(candidate))
        except (TTFError, OSError):
            continue
        if all(font.face.charToGlyph.get(codepoint) for codepoint in characters):
            pdfmetrics.registerFont(font)
            return font.fontName
    raise FontUnavailable("No supported local font covers all digest characters.")


def render_pdf(data: dict, output: Path) -> None:
    font = find_font(data)
    base = ParagraphStyle(
        "Digest", fontName=font, fontSize=11, leading=17, alignment=TA_LEFT,
        wordWrap="CJK", textColor=colors.HexColor("#21312e"),
    )
    title = ParagraphStyle("DigestTitle", parent=base, fontSize=23, leading=30,
                           spaceAfter=7, keepWithNext=True)
    meta = ParagraphStyle("DigestMeta", parent=base, fontSize=10, leading=15,
                          textColor=colors.HexColor("#52615e"), keepWithNext=True)
    overview = ParagraphStyle("DigestOverview", parent=base, spaceBefore=13, spaceAfter=4)
    section_header = ParagraphStyle("DigestSection", parent=base, fontSize=14, leading=20,
                                    spaceBefore=16, spaceAfter=5, keepWithNext=True,
                                    textColor=colors.HexColor("#116658"))
    item_title = ParagraphStyle("DigestItem", parent=base, fontSize=11.5, leading=17,
                                spaceBefore=7, spaceAfter=2, keepWithNext=True)
    link_style = ParagraphStyle("DigestLink", parent=base, fontSize=10, leading=15,
                                spaceBefore=3)

    def paragraph(value: str, style: ParagraphStyle) -> Paragraph:
        return Paragraph(escape(value.strip()).replace("\n", "<br/>"), style)

    story = [paragraph(data["title"], title), paragraph(data["group"], meta),
             paragraph(data["period"], meta)]
    if data.get("overview", "").strip():
        story.append(paragraph(data["overview"], overview))
    for section in data["sections"]:
        story.append(paragraph(section["heading"], section_header))
        for item in section["items"]:
            story.append(paragraph(item["title"], item_title))
            story.append(paragraph(item["body"], base))
            for link in item.get("links", []):
                label = escape(link["label"].strip())
                url = escape(link["url"].strip())
                story.append(Paragraph(f'<link href="{url}" color="#0b6054"><u>{label}</u></link>',
                                       link_style))

    SimpleDocTemplate(
        str(output), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
        topMargin=17 * mm, bottomMargin=16 * mm, title=data["title"], author="",
    ).build(story)
