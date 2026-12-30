"""Structured JSON export helper."""

import json
from typing import Any


def generate_json_report(analysis: dict[str, Any]) -> bytes:
    """Serialize analysis payload cleanly as formatted UTF-8 JSON."""
    return json.dumps(analysis, indent=2, ensure_ascii=False, default=str).encode("utf-8")
