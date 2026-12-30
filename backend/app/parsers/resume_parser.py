"""Resume structure parser, contact/link extractor, profile detector, and ATS formatting auditor."""

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.parsers.text_extractor import ExtractedDocument

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{3,5}\)?[\s.\-]?)?\d{3,5}[\s.\-]?\d{4,5}(?!\d)")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com|linkedin\.com|gitlab\.com|leetcode\.com|kaggle\.com|medium\.com|behance\.net|dribbble\.com)/[A-Za-z0-9_\-./]+|https?://[A-Za-z0-9.\-]+\.[A-Za-z]{2,}(?:/[A-Za-z0-9_\-./?%&=]*)?", re.IGNORECASE)
BULLET_LINE_RE = re.compile(r"^\s*([\-*•▪●◦‣·➤→–—]|\d+[.)])\s+")
MONTH_NAME_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
DATE_RANGE_RE = re.compile(
    r"(?P<start_mon>(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*)?[\s.,\-/]*"
    r"(?P<start_yr>(?:19|20)\d{2})\s*(?:\-|–|—|to)\s*"
    r"(?:(?P<end_present>present|current|ongoing|till\s*date|now)|"
    r"(?:(?P<end_mon>(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*)?[\s.,\-/]*"
    r"(?P<end_yr>(?:19|20)\d{2})))",
    re.IGNORECASE,
)
EXPLICIT_YEARS_RE = re.compile(r"\b(\d{1,2}(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)?", re.IGNORECASE)

STANDARD_SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("summary", re.compile(r"^(?:professional\s+summary|executive\s+summary|summary|profile|about\s+me|career\s+objective|objective)$", re.IGNORECASE)),
    ("skills", re.compile(r"^(?:technical\s+skills|core\s+competencies|skills|skills\s*(?:&|and)\s*technologies|technologies|tech\s+stack|tools\s*(?:&|and)\s*technologies)$", re.IGNORECASE)),
    ("experience", re.compile(r"^(?:work\s+experience|professional\s+experience|experience|employment\s+history|career\s+history|work\s+history)$", re.IGNORECASE)),
    ("internships", re.compile(r"^(?:internship\s+experience|internships|industrial\s+training|training\s*(?:&|and)\s*internships)$", re.IGNORECASE)),
    ("projects", re.compile(r"^(?:projects|academic\s+projects|personal\s+projects|key\s+projects|selected\s+projects|software\s+projects|technical\s+projects)$", re.IGNORECASE)),
    ("education", re.compile(r"^(?:education|academic\s+background|academic\s+qualifications|qualifications|educational\s+qualifications)$", re.IGNORECASE)),
    ("certifications", re.compile(r"^(?:certifications|certificates|licenses\s*(?:&|and)\s*certifications|certifications\s*(?:&|and)\s*achievements|courses\s*(?:&|and)\s*certifications)$", re.IGNORECASE)),
    ("achievements", re.compile(r"^(?:achievements|honors\s*(?:&|and)\s*awards|awards|honors|accomplishments|extracurricular(?:\s+activities)?)$", re.IGNORECASE)),
    ("publications", re.compile(r"^(?:publications|research|research\s+publications|papers|patents)$", re.IGNORECASE)),
    ("coursework", re.compile(r"^(?:relevant\s+coursework|coursework|courses)$", re.IGNORECASE)),
]

UNUSUAL_HEADING_MAP: dict[str, str] = {
    "my story": "summary",
    "who i am": "summary",
    "superpowers": "skills",
    "my toolkit": "skills",
    "arsenal": "skills",
    "adventures": "experience",
    "my journey": "experience",
    "where i worked": "experience",
    "cool stuff i built": "projects",
    "things i made": "projects",
    "schooling": "education",
    "badges": "certifications",
}


@dataclass
class FormattingIssue:
    """Confirmed parsing problem or potential formatting risk."""

    code: str
    title: str
    severity: str  # confirmed_problem | potential_risk | info
    impact: str  # high | medium | low
    explanation: str
    recommendation: str
    evidence: str | None = None


@dataclass
class ParsedResume:
    """Structured representation of a resume after parsing and auditing."""

    raw_text: str
    source_type: str
    word_count: int
    page_count: int
    contact: dict[str, Any]
    links: list[dict[str, str]]
    sections: dict[str, str]
    section_headings_raw: list[str]
    unusual_headings: list[str]
    detected_profile: str  # student | fresher | experienced | career_switcher
    profile_confidence_note: str
    estimated_experience_years: float
    estimated_internship_months: int
    project_count: int
    has_quantified_outcomes: bool
    quantified_metric_count: int
    bullet_lines_count: int
    formatting_issues: list[FormattingIssue] = field(default_factory=list)
    formatting_metrics: dict[str, Any] = field(default_factory=dict)
    parser_warnings: list[str] = field(default_factory=list)
    parser_used: str = "direct_text"


def _normalize_heading_candidate(line: str) -> str:
    cleaned = re.sub(r"[:|\-_=*~]+$", "", line.strip())
    cleaned = re.sub(r"^[\-_=*~•▪●]+\s*", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _split_sections(text: str) -> tuple[dict[str, str], list[str], list[str], str]:
    """Segment resume lines into canonical sections and record raw headings."""
    lines = text.splitlines()
    sections: dict[str, list[str]] = {}
    header_lines: list[str] = []
    raw_headings: list[str] = []
    unusual_headings: list[str] = []
    current_section: str | None = None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_section:
                sections.setdefault(current_section, []).append("")
            continue

        candidate = _normalize_heading_candidate(stripped)
        matched_section: str | None = None
        if 2 <= len(candidate) <= 55 and not candidate.endswith("."):
            for section_key, pattern in STANDARD_SECTION_PATTERNS:
                if pattern.match(candidate):
                    matched_section = section_key
                    break
            if matched_section is None:
                low = candidate.lower()
                if low in UNUSUAL_HEADING_MAP:
                    matched_section = UNUSUAL_HEADING_MAP[low]
                    unusual_headings.append(candidate)

        if matched_section is not None:
            current_section = matched_section
            raw_headings.append(candidate)
            sections.setdefault(current_section, [])
            continue

        if current_section is None:
            header_lines.append(stripped)
        else:
            sections.setdefault(current_section, []).append(stripped)

    joined_sections = {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}
    # Check inline "Relevant Coursework:" inside education section.
    if "education" in joined_sections and "coursework" not in joined_sections:
        cw_match = re.search(r"relevant\s+coursework\s*:\s*(.+)", joined_sections["education"], re.IGNORECASE)
        if cw_match:
            joined_sections["coursework"] = cw_match.group(1).strip()
    return joined_sections, raw_headings, unusual_headings, "\n".join(header_lines)


def _extract_contact_and_links(header_text: str, full_text: str) -> tuple[dict[str, Any], list[dict[str, str]]]:
    emails = EMAIL_RE.findall(full_text)
    raw_phones = PHONE_RE.findall(header_text or full_text[:600])
    # Filter out year ranges like 2020-2024.
    phones = [p.strip() for p in raw_phones if len(re.sub(r"\D", "", p)) >= 10]
    urls_raw = URL_RE.findall(full_text)

    links: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for url in urls_raw:
        norm = url.rstrip(".,;)|")
        if norm.lower() in seen_urls:
            continue
        seen_urls.add(norm.lower())
        low = norm.lower()
        if "github.com" in low:
            kind = "github"
        elif "linkedin.com" in low:
            kind = "linkedin"
        elif "gitlab.com" in low:
            kind = "gitlab"
        elif "leetcode.com" in low or "kaggle.com" in low:
            kind = "coding_profile"
        else:
            kind = "portfolio"
        links.append({"type": kind, "url": norm if norm.startswith("http") else f"https://{norm}"})

    first_lines = [ln.strip() for ln in header_text.splitlines() if ln.strip()]
    candidate_name = None
    location_hint = None
    if first_lines:
        top = first_lines[0]
        if len(top.split()) <= 5 and "@" not in top and not re.search(r"\d{4}", top):
            candidate_name = top
        for ln in first_lines[1:4]:
            parts = [p.strip() for p in re.split(r"[|•·]", ln) if p.strip()]
            for p in parts:
                if "@" not in p and "http" not in p.lower() and not re.search(r"\d{7,}", p) and "," in p and len(p) <= 50:
                    location_hint = p
                    break
            if location_hint:
                break

    return (
        {
            "name_detected": candidate_name,
            "has_name": candidate_name is not None,
            "email": emails[0] if emails else None,
            "has_email": bool(emails),
            "phone_detected": bool(phones),
            "location": location_hint,
        },
        links,
    )


def _estimate_experience_months(section_text: str) -> tuple[int, list[str], bool]:
    """Sum non-overlapping date ranges in experience text and check format consistency."""
    if not section_text:
        return 0, [], True
    now = datetime.now(UTC)
    intervals: list[tuple[int, int]] = []
    formats_seen: set[str] = set()
    evidence: list[str] = []

    for match in DATE_RANGE_RE.finditer(section_text):
        sy = int(match.group("start_yr"))
        sm_raw = (match.group("start_mon") or "").lower()
        sm = MONTH_NAME_MAP.get(sm_raw[:3], 1) if sm_raw else 1
        formats_seen.add("month_year" if sm_raw else "year_only")

        if match.group("end_present"):
            ey, em = now.year, now.month
        else:
            ey = int(match.group("end_yr"))
            em_raw = (match.group("end_mon") or "").lower()
            em = MONTH_NAME_MAP.get(em_raw[:3], 12) if em_raw else 12
            formats_seen.add("month_year" if em_raw else "year_only")

        if 1990 <= sy <= now.year + 1 and sy <= ey <= now.year + 2:
            start_idx = sy * 12 + sm
            end_idx = max(start_idx, ey * 12 + em)
            if end_idx - start_idx <= 240:  # ignore spurious huge ranges
                intervals.append((start_idx, end_idx))
                evidence.append(match.group(0).strip())

    # Merge overlapping intervals so concurrent roles do not double-count.
    if not intervals:
        return 0, evidence, True
    intervals.sort()
    merged: list[list[int]] = [[intervals[0][0], intervals[0][1]]]
    for start, end in intervals[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    total_months = sum(max(1, end - start) for start, end in merged)
    is_consistent = len(formats_seen) <= 1
    return total_months, evidence, is_consistent


def _count_projects(projects_text: str) -> int:
    if not projects_text:
        return 0
    lines = [ln.strip() for ln in projects_text.splitlines() if ln.strip()]
    count = 0
    for line in lines:
        if BULLET_LINE_RE.match(line):
            continue
        if len(line) <= 120 and (
            "(" in line or "|" in line or " - " in line or (line[0].isupper() and not line.endswith("."))
        ):
            count += 1
    return max(1, count) if lines else 0


def _detect_profile(
    exp_years: float,
    intern_months: int,
    sections: dict[str, str],
    full_text: str,
) -> tuple[str, str]:
    now_year = datetime.now(UTC).year
    edu_text = sections.get("education", "")
    summary_text = sections.get("summary", "").lower()
    full_low = full_text.lower()

    if any(p in summary_text for p in ("career switch", "transitioning from", "pivoting from", "moving into")):
        return "career_switcher", "Summary explicitly indicates a career transition."

    future_grad = False
    for yr_str in re.findall(r"\b(20\d{2})\b", edu_text):
        yr = int(yr_str)
        if yr >= now_year:
            future_grad = True
            break

    if (
        future_grad
        and exp_years < 0.75
        and any(k in full_low for k in ("student", "final-year", "final year", "pursuing", "expected graduation"))
    ):
        return "student", "Detected current/upcoming graduation date and student indicators with under 1 year of full-time experience."

    if exp_years >= 1.5:
        return "experienced", f"Estimated approximately {exp_years:.1f} years of non-internship work experience from date ranges."

    if exp_years >= 0.8:
        return "fresher", f"Detected early-career experience (~{exp_years:.1f} years); treated as fresher/early-career by default."

    if "intern" in sections.get("experience", "").lower() or intern_months > 0 or sections.get("projects") or sections.get("coursework"):
        return "fresher", "No multi-year full-time work history detected; projects/education/internship indicators point to fresher profile."

    return "fresher", "Insufficient full-time work dates to classify as experienced; defaulting to fresher profile (manual override available)."


def _audit_formatting(
    doc: ExtractedDocument,
    sections: dict[str, str],
    contact: dict[str, Any],
    unusual_headings: list[str],
    date_consistent: bool,
) -> list[FormattingIssue]:
    issues: list[FormattingIssue] = []
    text = doc.text

    if doc.likely_scanned:
        issues.append(
            FormattingIssue(
                code="SCANNED_PDF",
                title="Image-based / scanned document detected",
                severity="confirmed_problem",
                impact="high",
                explanation="Very little selectable text could be extracted directly from this PDF. Many ATS parsers cannot read text embedded inside images.",
                recommendation="Export your resume directly from Word, Google Docs, or LaTeX as a text-selectable PDF or DOCX.",
                evidence=f"Extracted {doc.char_count} characters across {doc.page_count} page(s).",
            )
        )

    bad_glyphs = int(doc.metadata.get("replacement_glyphs", 0))
    if bad_glyphs >= 3:
        issues.append(
            FormattingIssue(
                code="UNREADABLE_GLYPHS",
                title="Unreadable characters or font-encoding artifacts",
                severity="confirmed_problem",
                impact="high",
                explanation="Replacement or corrupted glyph characters were found in the extracted text, which breaks keyword and skill matching.",
                recommendation="Use standard UTF-8-friendly fonts (Calibri, Arial, Inter, Roboto, Georgia) and re-export the file.",
                evidence=f"Detected {bad_glyphs} unreadable glyph character(s).",
            )
        )

    if not contact["has_email"]:
        issues.append(
            FormattingIssue(
                code="MISSING_EMAIL",
                title="No email address detected",
                severity="confirmed_problem",
                impact="high",
                explanation="Recruiters and ATS systems rely on a plain-text email address in the main body to contact you and link applications.",
                recommendation="Place a professional email address in plain text near the top of page 1 (not inside an image or header box).",
            )
        )

    if not contact["phone_detected"]:
        issues.append(
            FormattingIssue(
                code="MISSING_PHONE",
                title="No phone number detected",
                severity="potential_risk",
                impact="low",
                explanation="A phone number was not found. While email is mandatory, omitting a phone number can slow recruiter outreach.",
                recommendation="Add a reachable phone number with country code if appropriate for the target region.",
            )
        )

    if doc.likely_multi_column:
        issues.append(
            FormattingIssue(
                code="MULTI_COLUMN_LAYOUT",
                title="Potential multi-column layout",
                severity="potential_risk",
                impact="medium",
                explanation="Side-by-side text columns were detected. Some ATS parsers read across columns horizontally, scrambling sentences and dates.",
                recommendation="Verify the extracted text preview tab; if lines look mixed up, switch to a clean single-column layout.",
                evidence=f"{doc.metadata.get('multi_column_pages', 1)} page(s) showed split horizontal text columns.",
            )
        )

    if doc.table_count >= 2:
        issues.append(
            FormattingIssue(
                code="MULTIPLE_TABLES",
                title="Multiple tables detected",
                severity="potential_risk",
                impact="medium",
                explanation="Using tables to arrange resume sections can distort reading order in older ATS parsers.",
                recommendation="Replace layout tables with standard headings, spacing, and bullet lists.",
                evidence=f"Detected {doc.table_count} table(s).",
            )
        )

    if doc.image_count >= 2:
        issues.append(
            FormattingIssue(
                code="EXCESSIVE_GRAPHICS",
                title="Multiple embedded images or graphics",
                severity="potential_risk",
                impact="low",
                explanation="Skill bars, icons, badges, or embedded graphics cannot be reliably parsed as text by ATS software.",
                recommendation="Represent skills, proficiency, and contact labels in plain text instead of icons or progress bars.",
                evidence=f"Detected {doc.image_count} embedded image object(s).",
            )
        )

    if unusual_headings:
        issues.append(
            FormattingIssue(
                code="UNUSUAL_HEADINGS",
                title="Non-standard section headings",
                severity="potential_risk",
                impact="medium",
                explanation="Creative section titles reduce the chance that ATS parsers categorize experience, skills, and education correctly.",
                recommendation="Rename creative headings to standard labels such as Summary, Skills, Experience, Projects, and Education.",
                evidence=", ".join(unusual_headings[:5]),
            )
        )

    if not date_consistent:
        issues.append(
            FormattingIssue(
                code="INCONSISTENT_DATES",
                title="Inconsistent date formats",
                severity="potential_risk",
                impact="low",
                explanation="Mixing year-only dates (e.g., 2022-2024) with month-year dates (e.g., Jan 2023 - Present) makes timeline parsing and experience calculation harder.",
                recommendation="Use one consistent format such as 'Mon YYYY - Mon YYYY' across all experience, internship, and education entries.",
            )
        )

    bullets_found: set[str] = set()
    for line in text.splitlines():
        m = BULLET_LINE_RE.match(line)
        if m:
            tok = m.group(1)
            bullets_found.add("numbered" if tok[0].isdigit() else tok)
    if len(bullets_found) >= 3:
        issues.append(
            FormattingIssue(
                code="INCONSISTENT_BULLETS",
                title="Inconsistent bullet point styles",
                severity="potential_risk",
                impact="low",
                explanation="Multiple different bullet markers were detected, which reduces visual polish and consistency.",
                recommendation="Standardize on a single plain bullet character (such as '-' or standard round bullets).",
                evidence=f"Detected {len(bullets_found)} distinct bullet styles.",
            )
        )

    special_chars = len(re.findall(r"[★☆✓✔✦✧◆◇■□▲△►◄|~`^]", text))
    if doc.char_count > 0 and special_chars > max(12, int(doc.char_count * 0.015)):
        issues.append(
            FormattingIssue(
                code="EXCESSIVE_SPECIAL_CHARS",
                title="High density of decorative symbols",
                severity="potential_risk",
                impact="low",
                explanation="Decorative symbols (stars, checkmarks, arrows, shapes) often fail to decode cleanly across ATS systems.",
                recommendation="Remove decorative icons and replace separators with clean whitespace or simple hyphens.",
                evidence=f"Found {special_chars} decorative symbol character(s).",
            )
        )

    if doc.page_count > 3:
        issues.append(
            FormattingIssue(
                code="LONG_DOCUMENT",
                title="Resume length exceeds typical expectations",
                severity="info",
                impact="low",
                explanation="Most students/freshers use 1 page and experienced engineers typically use 1-2 pages (occasionally 3 for senior/academic CVs).",
                recommendation="Trim older, repetitive, or irrelevant details to keep the resume tightly focused on the target role.",
                evidence=f"{doc.page_count} pages ({doc.word_count} words).",
            )
        )

    if len(sections) <= 1 and doc.word_count >= 120:
        issues.append(
            FormattingIssue(
                code="FLAT_STRUCTURE",
                title="Clear section headings not detected",
                severity="confirmed_problem",
                impact="medium",
                explanation="The parser could not reliably split this resume into standard sections, which weakens section-level evaluation and ATS parsing.",
                recommendation="Add clear standalone headings such as PROFESSIONAL SUMMARY, TECHNICAL SKILLS, EXPERIENCE, PROJECTS, and EDUCATION.",
            )
        )

    return issues


def parse_resume(doc: ExtractedDocument) -> ParsedResume:
    """Parse extracted document text into a structured resume model."""
    sections, raw_headings, unusual_headings, header_text = _split_sections(doc.text)
    contact, links = _extract_contact_and_links(header_text, doc.text)

    exp_text = sections.get("experience", "")
    intern_text = sections.get("internships", "")
    exp_months, exp_evidence, exp_consistent = _estimate_experience_months(exp_text)
    intern_months, _, intern_consistent = _estimate_experience_months(intern_text)

    # Also detect explicit mention of years of experience in summary (never overrides real dates if lower, used as hint).
    explicit_years = [float(m.group(1)) for m in EXPLICIT_YEARS_RE.finditer(sections.get("summary", ""))]
    exp_years = round(exp_months / 12.0, 2)
    if exp_years == 0.0 and explicit_years and not any(k in exp_text.lower() for k in ("intern",)):
        # Only use summary claim cautiously when summary explicitly states it AND experience section exists.
        if exp_text:
            exp_years = min(max(explicit_years), 20.0)

    # Distinguish pure internship lines inside experience section.
    if exp_text and "intern" in exp_text.lower() and not intern_text:
        non_intern_lines = [ln for ln in exp_text.splitlines() if "intern" not in ln.lower()]
        if len(non_intern_lines) < len(exp_text.splitlines()) * 0.65 and exp_years <= 0.6:
            intern_months = max(intern_months, exp_months)
            exp_months = 0
            exp_years = 0.0

    project_count = _count_projects(sections.get("projects", ""))
    metric_matches = re.findall(
        r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|s|sec|seconds?|minutes?|hours?|days?|users?|requests?|orders?|endpoints?|tests?|k\+|\+|m\+|cr|lakh)\b",
        doc.text,
        re.IGNORECASE,
    )
    bullet_lines = [ln for ln in doc.text.splitlines() if BULLET_LINE_RE.match(ln)]
    detected_profile, profile_note = _detect_profile(exp_years, intern_months, sections, doc.text)

    date_consistent = exp_consistent and intern_consistent
    issues = _audit_formatting(doc, sections, contact, unusual_headings, date_consistent)

    return ParsedResume(
        raw_text=doc.text,
        source_type=doc.file_type,
        word_count=doc.word_count,
        page_count=doc.page_count,
        contact=contact,
        links=links,
        sections=sections,
        section_headings_raw=raw_headings,
        unusual_headings=unusual_headings,
        detected_profile=detected_profile,
        profile_confidence_note=profile_note,
        estimated_experience_years=exp_years,
        estimated_internship_months=intern_months,
        project_count=project_count,
        has_quantified_outcomes=len(metric_matches) > 0,
        quantified_metric_count=len(metric_matches),
        bullet_lines_count=len(bullet_lines),
        formatting_issues=issues,
        formatting_metrics={
            "table_count": doc.table_count,
            "image_count": doc.image_count,
            "likely_multi_column": doc.likely_multi_column,
            "likely_scanned": doc.likely_scanned,
            "ocr_used": doc.ocr_used,
            "date_consistent": date_consistent,
            "experience_date_spans": exp_evidence[:6],
            "sections_found": sorted(sections.keys()),
        },
        parser_warnings=doc.warnings,
        parser_used=doc.parser_used,
    )
