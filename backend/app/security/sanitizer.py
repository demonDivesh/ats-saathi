"""Input sanitization and safe filename handling."""

import re
import unicodedata
from pathlib import Path

CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
EXCESS_NEWLINES_RE = re.compile(r"\n{4,}")
ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")


def sanitize_text(text: str, max_length: int = 120000) -> str:
    """Normalize unicode, strip unsafe control/zero-width chars, and clamp length."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = ZERO_WIDTH_RE.sub("", normalized)
    normalized = CONTROL_CHAR_RE.sub(" ", normalized)
    normalized = EXCESS_NEWLINES_RE.sub("\n\n\n", normalized)
    lines = [MULTI_SPACE_RE.sub(" ", line).rstrip() for line in normalized.split("\n")]
    cleaned = "\n".join(lines).strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned


def sanitize_filename(filename: str | None) -> str:
    """Prevent path traversal and control characters in uploaded filenames."""
    if not filename:
        return "document.txt"
    base = Path(filename.replace("\\", "/")).name
    base = CONTROL_CHAR_RE.sub("", base).strip()
    base = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base)
    if not base or base in {".", ".."}:
        return "document.txt"
    return base[:120]


def mask_email(email: str) -> str:
    """Return a masked email string safe for logs or display summaries."""
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}"
