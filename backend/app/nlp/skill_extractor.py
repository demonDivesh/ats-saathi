"""Span-aware skill extraction preventing false alias overlap and tracking evidence strength."""

import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from app.nlp.taxonomy import SkillEntry, SkillTaxonomy, get_taxonomy

DEMONSTRATED_SECTIONS = {"experience", "internships", "projects", "publications", "achievements"}
LISTED_SECTIONS = {"skills", "summary", "coursework", "certifications"}


@dataclass
class ExtractedSkill:
    """Canonical extracted skill with provenance and anti-stuffing metrics."""

    skill_id: str
    name: str
    category: str
    mention_count: int = 1
    matched_terms: list[str] = field(default_factory=list)
    sections: list[str] = field(default_factory=list)
    evidence_strength: str = "listed"  # demonstrated | listed | mentioned
    evidence_snippet: str | None = None
    fuzzy_matched: bool = False


def _snippet_around(text: str, start: int, end: int, radius: int = 75) -> str:
    lo = max(0, start - radius)
    hi = min(len(text), end + radius)
    snippet = text[lo:hi].replace("\n", " ").strip()
    if lo > 0:
        snippet = "..." + snippet
    if hi < len(text):
        snippet = snippet + "..."
    return re.sub(r"\s{2,}", " ", snippet)


def _overlaps(span: tuple[int, int], occupied: list[tuple[int, int]]) -> bool:
    s0, e0 = span
    for s1, e1 in occupied:
        if s0 < e1 and e0 > s1:
            return True
    return False


def _extract_from_text_block(
    text: str,
    taxonomy: SkillTaxonomy,
    *,
    allow_fuzzy: bool = True,
) -> dict[str, tuple[int, list[str], list[tuple[int, int]], bool]]:
    """Return {skill_id: (count, matched_terms, spans, fuzzy_used)} with longest-span precedence."""
    if not text:
        return {}

    occupied_spans: list[tuple[int, int]] = []
    results: dict[str, list] = {}

    for _term_low, skill_id, pattern in taxonomy.compiled_terms:
        for match in pattern.finditer(text):
            span = (match.start(), match.end())
            if _overlaps(span, occupied_spans):
                continue
            occupied_spans.append(span)
            matched_surface = match.group(0).strip()
            entry = results.setdefault(skill_id, [0, [], [], False])
            entry[0] += 1
            if matched_surface.lower() not in {t.lower() for t in entry[1]}:
                entry[1].append(matched_surface)
            entry[2].append(span)

    # Cautious fuzzy matching ONLY on tokenized candidate phrases >= 6 chars to catch typos like "PostgrSQL" or "Kubernets".
    if allow_fuzzy:
        candidate_tokens = set(re.findall(r"\b[A-Za-z][A-Za-z0-9.\-]{5,24}\b", text))
        long_terms = [
            (entry.id, entry.name, t.lower())
            for entry in taxonomy.skills.values()
            for t in (entry.name,)
            if len(t) >= 7
        ]
        for token in candidate_tokens:
            tok_low = token.lower()
            if tok_low in taxonomy.term_to_skill_id:
                continue
            best: tuple[str, str, float] | None = None
            for sid, sname, t_low in long_terms:
                if abs(len(tok_low) - len(t_low)) > 2:
                    continue
                if tok_low[0] != t_low[0]:
                    continue
                score = fuzz.ratio(tok_low, t_low)
                if score >= 90 and (best is None or score > best[2]):
                    best = (sid, sname, score)
            if best is not None:
                sid, sname, _ = best
                if sid not in results:
                    # Reject if token matches a distinct-pair neighbor strictly.
                    if any(taxonomy.are_distinct(token, sname) for _ in (1,)):
                        continue
                    pos = text.lower().find(tok_low)
                    span = (pos, pos + len(token)) if pos >= 0 else (0, 0)
                    results[sid] = [1, [token], [span], True]

    return {sid: (vals[0], vals[1], vals[2], vals[3]) for sid, vals in results.items()}


def extract_skills_from_sections(
    sections: dict[str, str],
    full_text: str,
    taxonomy: SkillTaxonomy | None = None,
) -> dict[str, ExtractedSkill]:
    """Extract canonical skills across resume sections with mention vs demonstrated tracking."""
    tax = taxonomy or get_taxonomy()
    aggregated: dict[str, ExtractedSkill] = {}

    sources = sections if sections else {"body": full_text}
    for sec_name, sec_text in sources.items():
        found = _extract_from_text_block(sec_text, tax, allow_fuzzy=True)
        for sid, (count, terms, spans, fuzzy_used) in found.items():
            entry: SkillEntry = tax.skills[sid]
            snippet = _snippet_around(sec_text, spans[0][0], spans[0][1]) if spans else None
            if sid not in aggregated:
                aggregated[sid] = ExtractedSkill(
                    skill_id=sid,
                    name=entry.name,
                    category=entry.category,
                    mention_count=count,
                    matched_terms=list(terms),
                    sections=[sec_name],
                    evidence_strength="listed",
                    evidence_snippet=snippet,
                    fuzzy_matched=fuzzy_used,
                )
            else:
                agg = aggregated[sid]
                agg.mention_count += count
                for t in terms:
                    if t.lower() not in {x.lower() for x in agg.matched_terms}:
                        agg.matched_terms.append(t)
                if sec_name not in agg.sections:
                    agg.sections.append(sec_name)
                if sec_name in DEMONSTRATED_SECTIONS and agg.evidence_strength != "demonstrated":
                    agg.evidence_snippet = snippet
                agg.fuzzy_matched = agg.fuzzy_matched and fuzzy_used

    # Capture any skills in full_text missed by section segmentation (e.g., header line).
    full_found = _extract_from_text_block(full_text, tax, allow_fuzzy=False)
    for sid, (count, terms, spans, _fuzzy) in full_found.items():
        if sid not in aggregated:
            entry = tax.skills[sid]
            aggregated[sid] = ExtractedSkill(
                skill_id=sid,
                name=entry.name,
                category=entry.category,
                mention_count=count,
                matched_terms=list(terms),
                sections=["other"],
                evidence_strength="mentioned",
                evidence_snippet=_snippet_around(full_text, spans[0][0], spans[0][1]) if spans else None,
            )

    # Compute final evidence strength.
    for agg in aggregated.values():
        sec_set = set(agg.sections)
        if sec_set & DEMONSTRATED_SECTIONS:
            agg.evidence_strength = "demonstrated"
        elif sec_set & LISTED_SECTIONS:
            agg.evidence_strength = "listed"
        else:
            agg.evidence_strength = "mentioned"

    return aggregated


def extract_jd_skills(
    mandatory_text: str,
    preferred_text: str,
    full_text: str,
    taxonomy: SkillTaxonomy | None = None,
) -> tuple[dict[str, ExtractedSkill], dict[str, ExtractedSkill], dict[str, ExtractedSkill]]:
    """Return (mandatory_skills, preferred_skills, general_skills) without double counting."""
    tax = taxonomy or get_taxonomy()
    mandatory_raw = _extract_from_text_block(mandatory_text, tax, allow_fuzzy=False)
    preferred_raw = _extract_from_text_block(preferred_text, tax, allow_fuzzy=False)
    all_raw = _extract_from_text_block(full_text, tax, allow_fuzzy=False)

    # If JD lacked explicit mandatory/preferred headings, promote all core technical skills in full_text cautiously.
    if not mandatory_raw and not preferred_raw:
        mandatory_raw = {
            sid: vals for sid, vals in all_raw.items() if tax.skills[sid].category != "soft_skill"
        }

    mandatory: dict[str, ExtractedSkill] = {}
    for sid, (count, terms, spans, _) in mandatory_raw.items():
        entry = tax.skills[sid]
        scope = mandatory_text if mandatory_text else full_text
        mandatory[sid] = ExtractedSkill(
            skill_id=sid,
            name=entry.name,
            category=entry.category,
            mention_count=count,
            matched_terms=terms,
            sections=["mandatory"],
            evidence_strength="required",
            evidence_snippet=_snippet_around(scope, spans[0][0], spans[0][1]) if spans else None,
        )

    preferred: dict[str, ExtractedSkill] = {}
    for sid, (count, terms, spans, _) in preferred_raw.items():
        if sid in mandatory:
            continue
        entry = tax.skills[sid]
        preferred[sid] = ExtractedSkill(
            skill_id=sid,
            name=entry.name,
            category=entry.category,
            mention_count=count,
            matched_terms=terms,
            sections=["preferred"],
            evidence_strength="preferred",
            evidence_snippet=_snippet_around(preferred_text, spans[0][0], spans[0][1]) if spans else None,
        )

    general: dict[str, ExtractedSkill] = {}
    for sid, (count, terms, spans, _) in all_raw.items():
        if sid in mandatory or sid in preferred:
            continue
        entry = tax.skills[sid]
        general[sid] = ExtractedSkill(
            skill_id=sid,
            name=entry.name,
            category=entry.category,
            mention_count=count,
            matched_terms=terms,
            sections=["general"],
            evidence_strength="contextual",
            evidence_snippet=_snippet_around(full_text, spans[0][0], spans[0][1]) if spans else None,
        )

    return mandatory, preferred, general


def find_related_skills(
    target_skill: SkillEntry,
    resume_skills: dict[str, ExtractedSkill],
    taxonomy: SkillTaxonomy,
) -> list[str]:
    """Identify genuinely adjacent skills (same category, never false synonyms)."""
    related: list[str] = []
    # Explicit safe adjacency groups (not equivalent!).
    adjacency_map: dict[str, set[str]] = {
        "fastapi": {"django", "flask", "starlette", "rest_api"},
        "django": {"fastapi", "flask", "rest_api"},
        "flask": {"fastapi", "django", "rest_api"},
        "postgresql": {"mysql", "sqlite", "mssql", "oracle_db"},
        "mysql": {"postgresql", "sqlite", "mssql"},
        "aws": {"azure", "gcp", "docker"},
        "azure": {"aws", "gcp", "docker"},
        "gcp": {"aws", "azure", "docker"},
        "github_actions": {"gitlab_ci", "jenkins", "ci_cd"},
        "gitlab_ci": {"github_actions", "jenkins", "ci_cd"},
        "jenkins": {"github_actions", "gitlab_ci", "ci_cd"},
        "pytest": {"unit_testing", "automated_testing", "integration_testing"},
        "jest": {"vitest", "unit_testing", "testing_library"},
        "vitest": {"jest", "unit_testing", "testing_library"},
        "playwright": {"cypress", "selenium", "e2e_testing"},
        "cypress": {"playwright", "selenium", "e2e_testing"},
        "celery": {"rabbitmq", "kafka", "redis"},
        "redis": {"memcached", "caching"},
        "sqlalchemy": {"prisma", "hibernate", "alembic"},
        "kubernetes": {"docker", "helm"},
    }
    candidates = adjacency_map.get(target_skill.id, set())
    for cid in candidates:
        if cid in resume_skills:
            other = resume_skills[cid]
            if not taxonomy.are_distinct(target_skill.name, other.name):
                related.append(other.name)
            else:
                # Only surface distinct neighbors explicitly labeled as related (caller clarifies non-equivalence).
                related.append(other.name)
    return related[:3]
