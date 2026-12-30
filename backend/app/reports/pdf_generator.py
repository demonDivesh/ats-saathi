"""Professional ReportLab PDF report generator for ATS Saathi analyses."""

import io
from datetime import UTC, datetime
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#0F2342")
BLUE = colors.HexColor("#1D4ED8")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
GREEN = colors.HexColor("#15803D")
AMBER = colors.HexColor("#B45309")
RED = colors.HexColor("#B91C1C")


def _score_color(score: float) -> colors.Color:
    if score >= 80:
        return GREEN
    if score >= 60:
        return AMBER
    return RED


def _safe(text: Any) -> str:
    return escape(str(text or "")).replace("\n", "<br/>")


def generate_pdf_report(analysis: dict[str, Any]) -> bytes:
    """Render an analysis result payload into a clean, multi-page PDF byte string."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="ATS Saathi Resume Analysis Report",
        author="ATS Saathi",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleATS", parent=styles["Heading1"], fontSize=20, textColor=NAVY, spaceAfter=4)
    subtitle_style = ParagraphStyle("SubATS", parent=styles["Normal"], fontSize=9.5, textColor=SLATE, spaceAfter=8)
    h2_style = ParagraphStyle("H2ATS", parent=styles["Heading2"], fontSize=12.5, textColor=NAVY, spaceBefore=12, spaceAfter=5)
    body_style = ParagraphStyle("BodyATS", parent=styles["Normal"], fontSize=9.2, textColor=colors.HexColor("#1E293B"), leading=13, spaceAfter=4)
    small_style = ParagraphStyle("SmallATS", parent=styles["Normal"], fontSize=7.8, textColor=SLATE, leading=10.5)

    story: list[Any] = []

    overall_score = float(analysis.get("overall_score", 0))
    classification = analysis.get("classification", "Unknown")
    job_title = analysis.get("job_title") or "Target Role"
    company = analysis.get("company_name") or ""
    date_str = analysis.get("analyzed_at") or datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    feedback = analysis.get("feedback") or {}

    # Header banner table
    header_data = [
        [
            Paragraph("<b>ATS SAATHI</b><br/><font size='8' color='#CBD5E1'>Real Scores. Honest Feedback. Better Opportunities.</font>", ParagraphStyle("HdrL", textColor=colors.white, fontSize=15, leading=18)),
            Paragraph(f"<font size='8' color='#CBD5E1'>COMPATIBILITY SCORE</font><br/><b><font size='20'>{overall_score:.1f} / 100</font></b><br/><font size='8.5'>{_safe(classification)}</font>", ParagraphStyle("HdrR", textColor=colors.white, alignment=2, leading=18)),
        ]
    ]
    header_tbl = Table(header_data, colWidths=[118 * mm, 60 * mm])
    header_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(header_tbl)
    story.append(Spacer(1, 8))

    meta_line = f"<b>Target Role:</b> {_safe(job_title)}"
    if company:
        meta_line += f" | <b>Company:</b> {_safe(company)}"
    meta_line += f" | <b>Mode:</b> {_safe(feedback.get('mode', 'standard').replace('_', ' ').title())} | <b>Profile:</b> {_safe(analysis.get('profile_used', 'auto').title())} | <b>Date:</b> {_safe(str(date_str)[:19])}"
    story.append(Paragraph(meta_line, subtitle_style))

    # Honest summary narrative
    story.append(Paragraph("Executive Summary", h2_style))
    story.append(Paragraph(f"<b>{_safe(feedback.get('headline', ''))}</b>", body_style))
    story.append(Paragraph(_safe(feedback.get("narrative", "")), body_style))

    # Category Score Breakdown
    story.append(Paragraph("Category Score Breakdown", h2_style))
    cat_rows = [["Category", "Score", "Weight", "Contribution", "Notes"]]
    for cat in analysis.get("categories", []):
        cat_rows.append(
            [
                Paragraph(_safe(cat.get("label")), small_style),
                f"{float(cat.get('score', 0)):.1f}/100" if cat.get("evaluated", True) else "N/A",
                f"{float(cat.get('effective_weight', 0)):.1f}%",
                f"{float(cat.get('weighted_contribution', 0)):.2f}",
                Paragraph(_safe(cat.get("explanation") or cat.get("unavailable_reason") or ""), small_style),
            ]
        )
    cat_tbl = Table(cat_rows, colWidths=[45 * mm, 20 * mm, 16 * mm, 20 * mm, 77 * mm], repeatRows=1)
    cat_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(cat_tbl)

    # Skill Gaps Summary
    story.append(Paragraph("Skills Analysis", h2_style))
    gaps = analysis.get("skill_gaps") or {}
    skill_summary = [
        ("Matched Mandatory Skills", [s.get("name") for s in gaps.get("matched_mandatory", [])]),
        ("Missing Mandatory Skills", [s.get("name") for s in gaps.get("missing_mandatory", [])]),
        ("Matched Preferred Skills", [s.get("name") for s in gaps.get("matched_preferred", [])]),
        ("Missing Preferred Skills", [s.get("name") for s in gaps.get("missing_preferred", [])]),
        ("Needs Stronger Evidence", [s.get("name") for s in gaps.get("weak_evidence", [])]),
    ]
    sk_rows = [["Group", "Skills"]]
    for label, names in skill_summary:
        sk_rows.append([label, Paragraph(_safe(", ".join(names) if names else "None"), small_style)])
    sk_tbl = Table(sk_rows, colWidths=[50 * mm, 128 * mm], repeatRows=1)
    sk_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.3),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(sk_tbl)

    # Eligibility
    eligibility = analysis.get("eligibility") or []
    if eligibility:
        story.append(Paragraph("Eligibility Findings", h2_style))
        el_rows = [["Criterion", "Status", "Required", "Candidate Evidence"]]
        for el in eligibility:
            el_rows.append(
                [
                    Paragraph(_safe(el.get("criterion")), small_style),
                    str(el.get("status", "")).replace("_", " ").title(),
                    Paragraph(_safe(el.get("required")), small_style),
                    Paragraph(_safe(el.get("candidate_evidence")), small_style),
                ]
            )
        el_tbl = Table(el_rows, colWidths=[40 * mm, 26 * mm, 52 * mm, 60 * mm], repeatRows=1)
        el_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(el_tbl)

    # Formatting Audit
    fmt_issues = analysis.get("formatting_issues") or []
    story.append(Paragraph("ATS Formatting Analysis", h2_style))
    if not fmt_issues:
        story.append(Paragraph("No confirmed parsing problems or significant formatting risks detected.", body_style))
    else:
        for fi in fmt_issues[:10]:
            sev = str(fi.get("severity", "")).replace("_", " ").title()
            story.append(
                Paragraph(
                    f"<b>[{_safe(sev)}] {_safe(fi.get('title'))}:</b> {_safe(fi.get('explanation'))} <i>Action:</i> {_safe(fi.get('recommendation'))}",
                    small_style,
                )
            )
            story.append(Spacer(1, 2))

    # Prioritized Roadmap
    roadmap = feedback.get("roadmap") or []
    if roadmap:
        story.append(Paragraph("Prioritized Action Plan", h2_style))
        rm_rows = [["#", "Priority", "Action Step", "Details"]]
        for step in roadmap:
            rm_rows.append(
                [
                    str(step.get("rank", "")),
                    str(step.get("priority", "")).upper(),
                    Paragraph(f"<b>{_safe(step.get('title'))}</b>", small_style),
                    Paragraph(_safe(step.get("description")), small_style),
                ]
            )
        rm_tbl = Table(rm_rows, colWidths=[8 * mm, 20 * mm, 48 * mm, 102 * mm], repeatRows=1)
        rm_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(rm_tbl)

    # Disclaimer footer
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER))
    story.append(Spacer(1, 4))
    algo_ver = analysis.get("algorithm_version", "1.0.0")
    method = (analysis.get("capabilities_used") or {}).get("semantic_method", "tfidf_only")
    story.append(
        Paragraph(
            f"<b>Methodology & Disclaimer:</b> Generated by ATS Saathi scoring algorithm v{_safe(algo_ver)} "
            f"(matching method: {_safe(method)}). Scores reflect internal weighted compatibility criteria, "
            "NOT an official employer ATS score, and do NOT guarantee shortlisting or hiring outcomes. "
            "Do not add skills or achievements you do not genuinely possess.",
            small_style,
        )
    )
    _ = title_style, _score_color, BLUE

    doc.build(story)
    return buffer.getvalue()
