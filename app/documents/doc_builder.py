"""
Assembles a DraftDocument into a polished .docx file using python-docx.
"""
from __future__ import annotations

import os
import re
from datetime import datetime

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor, Inches

from app.models.models import DraftDocument

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

_ACCENT_COLOR = RGBColor(0x1F, 0x3A, 0x5F)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return slug or "document"


def build_docx(draft: DraftDocument) -> str:
    doc = Document()

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    title = doc.add_heading(draft.title, level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in title.runs:
        run.font.color.rgb = _ACCENT_COLOR

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = subtitle.add_run(
        f"{draft.doc_type.replace('_', ' ').title()}  |  Generated {datetime.now().strftime('%B %d, %Y')}"
    )
    sub_run.italic = True
    sub_run.font.size = Pt(11)
    sub_run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    doc.add_paragraph()

    for section in draft.sections:
        heading = doc.add_heading(section.heading, level=1)
        for run in heading.runs:
            run.font.color.rgb = _ACCENT_COLOR

        if section.body:
            for para_text in section.body.split("\n"):
                para_text = para_text.strip()
                if not para_text:
                    continue
                if para_text.startswith(("- ", "* ")):
                    doc.add_paragraph(para_text[2:].strip(), style="List Bullet")
                else:
                    doc.add_paragraph(para_text)

        if section.table_rows and len(section.table_rows) > 1:
            n_cols = len(section.table_rows[0])
            table = doc.add_table(rows=1, cols=n_cols)
            table.style = "Light Grid Accent 1"
            hdr_cells = table.rows[0].cells
            for i, header_text in enumerate(section.table_rows[0]):
                hdr_cells[i].text = str(header_text)
                for p in hdr_cells[i].paragraphs:
                    for r in p.runs:
                        r.font.bold = True
            for row_data in section.table_rows[1:]:
                row_cells = table.add_row().cells
                for i, cell_text in enumerate(row_data):
                    if i < n_cols:
                        row_cells[i].text = str(cell_text)

        doc.add_paragraph()

    footer_para = doc.add_paragraph()
    footer_run = footer_para.add_run("Generated autonomously by AI Agent Document Service.")
    footer_run.font.size = Pt(8)
    footer_run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    footer_run.italic = True

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{_slugify(draft.doc_type)}_{timestamp}.docx"
    filepath = os.path.join(OUTPUT_DIR, filename)
    doc.save(filepath)
    return filepath
