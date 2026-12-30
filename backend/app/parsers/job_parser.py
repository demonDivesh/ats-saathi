"""Job description parser distinguishing mandatory, preferred, and informational requirements."""

import re
from dataclasses import dataclass, field

from app.parsers.text_extractor import ExtractedDocument

MANDATORY_HEADER_RE = re.compile(
    r"^(?:required(?:\s+qualifications|\s+skills|\s+experience)?|must[\s\-]haves?|mandatory(?:\s+requirements|\s+skills)?|"
    r"minimum\s+qualifications|requirements|what\s+you\s+(?:bring|need)|who\s+you\s+are|basic\s+qualifications|key\s+requirements|"
    r"essential\s+(?:skills|qualifications))$",
    re.IGNORECASE,
)
PREFERRED_HEADER_RE = re.compile(
    r"^(?:preferred(?:\s+qualifications|\s+skills)?|nice\s+to\s+haves?|bonus(?:\s+skills|\s+points)?|"
    r"good\s+to\s+have|plus|optional|desired(?:\s+qualifications|\s+skills)?|additional\s+qualifications)$",
    re.IGNORECASE,
)
RESPONSIBILITY_HEADER_RE = re.compile(
    r"^(?:key\s+responsibilities|responsibilities|what\s+you(?:'|’)ll\s+do|role\s+responsibilities|duties|day[\s\-]to[\s\-]day)$",
    re.IGNORECASE,
)
EDUCATION_HEADER_RE = re.compile(r"^(?:education|educational\s+requirements|academic\s+qualifications)$", re.IGNORECASE)
ABOUT_HEADER_RE = re.compile(r"^(?:about\s+the\s+role|overview|role\s+overview|summary|job\s+summary|about\s+us)$", re.IGNORECASE)

TITLE_LINE_RE = re.compile(r"^(?:job\s+title|role|position)\s*[:\-]\s*(.+)$", re.IGNORECASE)
COMPANY_LINE_RE = re.compile(r"^(?:company|organization|employer)\s*[:\-]\s*(.+)$", re.IGNORECASE)
LOCATION_LINE_RE = re.compile(r"^(?:location|workplace)\s*[:\-]\s*(.+)$", re.IGNORECASE)
WORK_AUTH_RE = re.compile(
    r"(?:work\s+authorization|authorized\s+to\s+work|without\s+sponsorship|visa\s+sponsorship|citizenship|right\s+to\s+work)[^.\n]*\.?",
    re.IGNORECASE,
)
EXP_RANGE_RE = re.compile(
    r"\b(\d{1,2})\s*(?:\-|–|to)\s*(\d{1,2})\s*(?:\+)?\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
EXP_MIN_RE = re.compile(
    r"\b(\d{1,2})\s*\+\s*(?:years?|yrs?)\b|\b(?:at\s+least|minimum(?:\s+of)?)\s+(\d{1,2})\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
FRESHER_RE = re.compile(
    r"\b(?:fresher|freshers|entry[\s\-]level|0[\s\-]1\s*(?:years?|yrs?)|0[\s\-]2\s*(?:years?|yrs?)|new\s+grad(?:uate)?s?|recent\s+grad(?:uate)?s?|final[\s\-]year\s+students?|no\s+prior\s+full[\s\-]time)\b",
    re.IGNORECASE,
)
DEGREE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Bachelor's / B.Tech / B.E. / B.Sc", re.compile(r"\b(?:bachelor(?:'s|s)?|b\.?\s?tech|b\.?\s?e\.?|b\.?\s?sc|bs\s+in|bca)\b", re.IGNORECASE)),
    ("Master's / M.Tech / M.Sc / MCA", re.compile(r"\b(?:master(?:'s|s)?|m\.?\s?tech|m\.?\s?e\.?|m\.?\s?sc|ms\s+in|mca|mba)\b", re.IGNORECASE)),
    ("PhD / Doctorate", re.compile(r"\b(?:ph\.?\s?d|doctorate)\b", re.IGNORECASE)),
]
CERT_RE = re.compile(
    r"\b((?:aws|azure|gcp|google\s+cloud|cka|ckad|pmp|cissp|ceh|oracle|scrum\s+master|comptia)[a-z0-9\s\-]{0,40}(?:certified|certification|associate|professional|administrator|developer)?)\b",
    re.IGNORECASE,
)
INLINE_PREFERRED_RE = re.compile(r"\b(?:preferred|nice\s+to\s+have|is\s+a\s+plus|bonus|optional|familiarity\s+with|exposure\s+to)\b", re.IGNORECASE)
INLINE_MANDATORY_RE = re.compile(r"\b(?:must\s+have|required|mandatory|strong\s+(?:proficiency|experience|foundation)|hands[\s\-]on\s+experience|deep\s+expertise|proven\s+track\s+record|solid\s+experience)\b", re.IGNORECASE)


@dataclass
class ParsedJobDescription:
    """Structured job description representation."""

    raw_text: str
    job_title: str | None
    company_name: str | None
    mandatory_text: str
    preferred_text: str
    responsibilities_text: str
    education_requirements: list[str]
    certifications_mentioned: list[str]
    min_experience_years: float | None
    max_experience_years: float | None
    is_fresher_friendly: bool
    location: str | None
    work_authorization: str | None
    responsibilities: list[str] = field(default_factory=list)
    word_count: int = 0
    sections: dict[str, str] = field(default_factory=dict)


def _clean_heading(line: str) -> str:
    cleaned = re.sub(r"\([^)]*\)\s*$", "", line.strip())
    return re.sub(r"[:|\-_=*~]+$", "", cleaned).strip()


def parse_job_description(
    doc: ExtractedDocument,
    *,
    job_title_override: str | None = None,
    company_name_override: str | None = None,
) -> ParsedJobDescription:
    """Parse a job description into mandatory, preferred, eligibility, and context blocks."""
    text = doc.text
    lines = text.splitlines()

    detected_title = job_title_override.strip() if job_title_override and job_title_override.strip() else None
    detected_company = company_name_override.strip() if company_name_override and company_name_override.strip() else None
    detected_location: str | None = None

    sections: dict[str, list[str]] = {"overview": [], "mandatory": [], "preferred": [], "responsibilities": [], "education": []}
    current = "overview"

    for idx, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line:
            continue

        if detected_title is None:
            m_title = TITLE_LINE_RE.match(line)
            if m_title:
                detected_title = m_title.group(1).strip()
                continue
        if detected_company is None:
            m_comp = COMPANY_LINE_RE.match(line)
            if m_comp:
                detected_company = m_comp.group(1).strip()
                continue
        if detected_location is None:
            m_loc = LOCATION_LINE_RE.match(line)
            if m_loc:
                detected_location = m_loc.group(1).strip()
                continue

        heading = _clean_heading(line)
        if len(heading) <= 55:
            if MANDATORY_HEADER_RE.match(heading):
                current = "mandatory"
                continue
            if PREFERRED_HEADER_RE.match(heading):
                current = "preferred"
                continue
            if RESPONSIBILITY_HEADER_RE.match(heading):
                current = "responsibilities"
                continue
            if EDUCATION_HEADER_RE.match(heading):
                current = "education"
                continue
            if ABOUT_HEADER_RE.match(heading):
                current = "overview"
                continue

        # Heuristic title from very first concise line if still absent.
        if idx == 0 and detected_title is None and 3 <= len(line) <= 80 and not line.endswith("."):
            detected_title = line

        sections[current].append(line)

    # Fallback sentence classification when JD has no explicit section headers.
    if not sections["mandatory"] and not sections["preferred"]:
        for ln in sections["overview"] + sections["responsibilities"]:
            if INLINE_PREFERRED_RE.search(ln):
                sections["preferred"].append(ln)
            elif INLINE_MANDATORY_RE.search(ln):
                sections["mandatory"].append(ln)

    mandatory_text = "\n".join(sections["mandatory"]).strip()
    preferred_text = "\n".join(sections["preferred"]).strip()
    responsibilities_text = "\n".join(sections["responsibilities"]).strip()
    education_text = "\n".join(sections["education"]).strip()

    # Re-check inline preferred statements and parenthetical alternatives (e.g., "(or similar ... such as Django)").
    refined_mandatory: list[str] = []
    extra_preferred: list[str] = []
    alt_paren_re = re.compile(r"\((?:[^)]*\b(?:such\s+as|e\.g\.|or\s+similar|including)\b[^)]*)\)", re.IGNORECASE)
    for ln in mandatory_text.splitlines():
        stripped = ln.strip()
        if re.search(r"\b(?:is\s+a\s+plus|nice\s+to\s+have|preferred|bonus)\b", stripped, re.IGNORECASE) and not re.search(r"\bmust\s+have\b|\bmandatory\b", stripped, re.IGNORECASE):
            extra_preferred.append(stripped)
        else:
            # Demote optional example frameworks inside parenthetical "or similar / such as" clauses to preferred.
            for m in alt_paren_re.finditer(stripped):
                inner = m.group(0)
                if re.search(r"\bor\s+similar\b|\bsuch\s+as\b", inner, re.IGNORECASE):
                    extra_preferred.append(inner)
            cleaned_line = alt_paren_re.sub(
                lambda m: "" if re.search(r"\bor\s+similar\b|\bsuch\s+as\b", m.group(0), re.IGNORECASE) else m.group(0),
                stripped,
            ).strip()
            refined_mandatory.append(cleaned_line if cleaned_line else stripped)
    mandatory_text = "\n".join(refined_mandatory).strip()
    if extra_preferred:
        preferred_text = (preferred_text + "\n" + "\n".join(extra_preferred)).strip()

    # Experience requirements extraction.
    is_fresher_friendly = bool(FRESHER_RE.search(text))
    min_exp: float | None = None
    max_exp: float | None = None
    range_match = EXP_RANGE_RE.search(text)
    if range_match:
        lo, hi = int(range_match.group(1)), int(range_match.group(2))
        if lo <= hi <= 25:
            min_exp, max_exp = float(lo), float(hi)
            if lo == 0:
                is_fresher_friendly = True
    else:
        min_match = EXP_MIN_RE.search(text)
        if min_match:
            val = int(min_match.group(1) or min_match.group(2))
            if 0 <= val <= 25:
                min_exp = float(val)
                if val <= 1:
                    is_fresher_friendly = True

    edu_reqs: list[str] = []
    edu_search_scope = education_text if education_text else text
    for label, pattern in DEGREE_PATTERNS:
        if pattern.search(edu_search_scope):
            edu_reqs.append(label)

    certs: list[str] = []
    for match in CERT_RE.finditer(text):
        phrase = match.group(1).strip()
        if "certif" in phrase.lower() or phrase.lower() in {"cka", "ckad", "pmp", "cissp", "ceh"}:
            if phrase.lower() not in {c.lower() for c in certs}:
                certs.append(phrase)

    work_auth_match = WORK_AUTH_RE.search(text)
    work_auth = work_auth_match.group(0).strip() if work_auth_match else None

    resp_lines = [
        re.sub(r"^\s*[\-*•▪●\d.)]+\s*", "", ln).strip()
        for ln in sections["responsibilities"]
        if len(ln.strip()) >= 12
    ]

    return ParsedJobDescription(
        raw_text=text,
        job_title=detected_title,
        company_name=detected_company,
        mandatory_text=mandatory_text,
        preferred_text=preferred_text,
        responsibilities_text=responsibilities_text,
        education_requirements=edu_reqs,
        certifications_mentioned=certs[:8],
        min_experience_years=min_exp,
        max_experience_years=max_exp,
        is_fresher_friendly=is_fresher_friendly,
        location=detected_location,
        work_authorization=work_auth,
        responsibilities=resp_lines[:15],
        word_count=doc.word_count,
        sections={k: "\n".join(v).strip() for k, v in sections.items() if v},
    )
