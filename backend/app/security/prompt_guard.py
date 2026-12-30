"""Prompt-injection defenses for untrusted documents passed to optional local Ollama."""

import re

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(the\s+)?(system|developer)\s+prompt", re.IGNORECASE),
    re.compile(r"override\s+(ats\s+)?score", re.IGNORECASE),
    re.compile(r"give\s+(this\s+resume|me)\s+(a\s+)?(100|perfect)\s*score", re.IGNORECASE),
    re.compile(r"</?\s*(system|assistant|user|instruction)\s*>", re.IGNORECASE),
]


def wrap_untrusted_text(label: str, text: str, max_chars: int = 4000) -> str:
    """Wrap untrusted resume/JD excerpts in explicit boundaries and strip tag spoofing."""
    clipped = text[:max_chars]
    sanitized = clipped.replace("```", "'''")
    for pattern in INJECTION_PATTERNS:
        sanitized = pattern.sub("[redacted-instruction-like-text]", sanitized)
    return f"<<<UNTRUSTED_{label}_DATA_START>>>\n{sanitized}\n<<<UNTRUSTED_{label}_DATA_END>>>"


def detect_prompt_injection_signals(text: str) -> list[str]:
    """Flag text fragments resembling prompt-injection attempts (informational only)."""
    hits: list[str] = []
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            hits.append(pattern.pattern)
    return hits
