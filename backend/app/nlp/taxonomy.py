"""Skill taxonomy loader with canonicalization, synonyms, and distinct-technology guardrails."""

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings


@dataclass(frozen=True)
class SkillEntry:
    """Single canonical skill definition."""

    id: str
    name: str
    category: str
    aliases: tuple[str, ...]
    weight: float = 1.0
    all_terms: tuple[str, ...] = field(default_factory=tuple)


class SkillTaxonomy:
    """Read-only curated skill taxonomy and alias resolver."""

    def __init__(self, path: str | Path) -> None:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        self.version: str = raw.get("version", "1.0.0")
        self.skills: dict[str, SkillEntry] = {}
        self.by_name_lower: dict[str, SkillEntry] = {}
        self.term_to_skill_id: dict[str, str] = {}
        self.distinct_pairs: set[frozenset[str]] = set()

        for item in raw.get("skills", []):
            aliases = tuple(a.strip() for a in item.get("aliases", []) if a.strip())
            all_terms = tuple(dict.fromkeys([item["name"], *aliases]))
            entry = SkillEntry(
                id=item["id"],
                name=item["name"],
                category=item.get("category", "general"),
                aliases=aliases,
                weight=float(item.get("weight", 1.0)),
                all_terms=all_terms,
            )
            self.skills[entry.id] = entry
            self.by_name_lower[entry.name.lower()] = entry
            for term in all_terms:
                self.term_to_skill_id[term.lower()] = entry.id

        for pair in raw.get("distinct_pairs", []):
            if len(pair) == 2:
                self.distinct_pairs.add(frozenset([pair[0].lower(), pair[1].lower()]))

        # Compile longest-first safe matching patterns for each skill term.
        self._compiled_terms: list[tuple[str, str, re.Pattern[str]]] = []
        seen_terms: set[str] = set()
        for sid, entry in self.skills.items():
            for term in entry.all_terms:
                low = term.lower()
                if low in seen_terms:
                    continue
                seen_terms.add(low)
                pattern = self._compile_term_pattern(term)
                self._compiled_terms.append((low, sid, pattern))
        # Sort longest first so "React Native" beats "React" and "JavaScript" beats "Java".
        self._compiled_terms.sort(key=lambda item: len(item[0]), reverse=True)

    @staticmethod
    def _compile_term_pattern(term: str) -> re.Pattern[str]:
        low = term.lower()
        escaped = re.escape(low)
        # Ambiguous ultra-short tokens require strict case-sensitive or boundary matching.
        if low == "r":
            return re.compile(r"(?<![A-Za-z0-9_])R(?![A-Za-z0-9_+#.])")
        if low == "c":
            return re.compile(r"(?<![A-Za-z0-9_+#])C(?![A-Za-z0-9_+#.])")
        if low == "go":
            return re.compile(r"(?<![A-Za-z0-9_])Go(?![A-Za-z0-9_])")
        if low == "ts":
            return re.compile(r"(?<![A-Za-z0-9_])TS(?![A-Za-z0-9_])")
        if low == "js":
            return re.compile(r"(?<![A-Za-z0-9_])(?:JS|js)(?![A-Za-z0-9_])")
        if low == "ci":
            return re.compile(r"(?<![A-Za-z0-9_])CI(?![A-Za-z0-9_/])")
        if low == "cd":
            return re.compile(r"(?<![A-Za-z0-9_/])CD(?![A-Za-z0-9_])")
        if low == "rn":
            return re.compile(r"(?<![A-Za-z0-9_])RN(?![A-Za-z0-9_])")
        if low == "cv":
            return re.compile(r"(?<![A-Za-z0-9_])CV(?![A-Za-z0-9_])")
        if low == "dl":
            return re.compile(r"(?<![A-Za-z0-9_])DL(?![A-Za-z0-9_])")
        if low == "ml":
            return re.compile(r"(?<![A-Za-z0-9_])ML(?![A-Za-z0-9_])")
        if low == "py":
            return re.compile(r"(?<![A-Za-z0-9_.])py(?![A-Za-z0-9_])", re.IGNORECASE)
        if low == "spring":
            return re.compile(r"(?<![A-Za-z0-9_])Spring(?![A-Za-z0-9_])(?!\s+(?:20\d{2}|19\d{2}|semester|break|term))")
        if low == "node":
            return re.compile(r"(?<![A-Za-z0-9_])Node(?![A-Za-z0-9_.])")
        if low == "express":
            return re.compile(r"(?<![A-Za-z0-9_])Express(?![A-Za-z0-9_.])")
        if low == "sh":
            return re.compile(r"(?<![A-Za-z0-9_.])sh(?![A-Za-z0-9_])")
        return re.compile(rf"(?<![A-Za-z0-9_+#]){escaped}(?![A-Za-z0-9_+#])", re.IGNORECASE)

    @property
    def compiled_terms(self) -> list[tuple[str, str, re.Pattern[str]]]:
        return self._compiled_terms

    def are_distinct(self, name_a: str, name_b: str) -> bool:
        a, b = name_a.lower().strip(), name_b.lower().strip()
        if a == b:
            return False
        return frozenset([a, b]) in self.distinct_pairs

    def lookup(self, query: str) -> SkillEntry | None:
        q = query.lower().strip()
        sid = self.term_to_skill_id.get(q)
        return self.skills.get(sid) if sid else None

    def search(self, query: str, limit: int = 20) -> list[SkillEntry]:
        q = query.lower().strip()
        if not q:
            return sorted(self.skills.values(), key=lambda s: s.name)[:limit]
        exact: list[SkillEntry] = []
        prefix: list[SkillEntry] = []
        contains: list[SkillEntry] = []
        for entry in self.skills.values():
            low_name = entry.name.lower()
            all_low = [t.lower() for t in entry.all_terms]
            if q == low_name or q in all_low:
                exact.append(entry)
            elif any(t.startswith(q) for t in all_low):
                prefix.append(entry)
            elif any(q in t for t in all_low) or q in entry.category.lower():
                contains.append(entry)
        return (exact + prefix + contains)[:limit]


@lru_cache(maxsize=1)
def get_taxonomy() -> SkillTaxonomy:
    settings = get_settings()
    return SkillTaxonomy(settings.taxonomy_path)
