"""Generate synthetic PDF and DOCX sample resumes and JDs from TXT samples."""

from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]
SAMPLES_DIR = ROOT / "datasets" / "samples"


def txt_to_pdf(src: Path, dest: Path) -> None:
    text = src.read_text(encoding="utf-8")
    doc = SimpleDocTemplate(
        str(dest),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, leading=13, spaceAfter=3)
    heading = ParagraphStyle("Heading", parent=styles["Heading3"], fontSize=11, leading=14, spaceBefore=6, spaceAfter=3)
    story = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 3))
            continue
        if line.isupper() and len(line) <= 50:
            story.append(Paragraph(f"<b>{escape(line)}</b>", heading))
        else:
            story.append(Paragraph(escape(line), body))
    doc.build(story)


def txt_to_docx(src: Path, dest: Path) -> None:
    text = src.read_text(encoding="utf-8")
    doc = Document()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.isupper() and len(line) <= 50:
            doc.add_heading(line, level=2)
        else:
            doc.add_paragraph(line)
    doc.save(str(dest))


def main() -> None:
    pairs = [
        ("resume_fresher_python.txt", "resume_fresher_python.pdf", "resume_fresher_python.docx"),
        ("resume_experienced_fullstack.txt", "resume_experienced_fullstack.pdf", "resume_experienced_fullstack.docx"),
        ("jd_backend_python.txt", "jd_backend_python.pdf", "jd_backend_python.docx"),
    ]
    for src_name, pdf_name, docx_name in pairs:
        src = SAMPLES_DIR / src_name
        if src.exists():
            txt_to_pdf(src, SAMPLES_DIR / pdf_name)
            txt_to_docx(src, SAMPLES_DIR / docx_name)
            print(f"Generated {pdf_name} and {docx_name}")


if __name__ == "__main__":
    main()
