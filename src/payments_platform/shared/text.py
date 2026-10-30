from __future__ import annotations

import html
import re

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")


def normalize_untrusted_text(value: str) -> str:
    """Store readable text while removing control characters."""
    return _CONTROL_CHARS.sub("", value).strip()


def escape_display_text(value: str) -> str:
    """Return server-owned display text safe for HTML-capable consumers."""
    return html.escape(normalize_untrusted_text(value), quote=True)
