"""Extract concise context snippets around matched query terms."""

from __future__ import annotations

import re


def extract_snippet(content: str, terms: list[str], window: int = 160) -> str:
    """Return a single-line snippet centered near the first matched term."""
    clean = " ".join(content.split())
    if not clean:
        return ""
    if not terms:
        return clean[:window] + ("..." if len(clean) > window else "")

    lower = clean.lower()
    first_pos = len(clean)
    for term in terms:
        idx = lower.find(term.lower())
        if idx != -1 and idx < first_pos:
            first_pos = idx

    if first_pos == len(clean):
        snippet = clean[:window]
    else:
        start = max(0, first_pos - window // 3)
        end = min(len(clean), start + window)
        snippet = clean[start:end]
        if start > 0:
            snippet = "..." + snippet
        if end < len(clean):
            snippet = snippet + "..."

    for term in sorted(set(terms), key=len, reverse=True):
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        snippet = pattern.sub(lambda m: f"[{m.group(0)}]", snippet)
    return snippet
