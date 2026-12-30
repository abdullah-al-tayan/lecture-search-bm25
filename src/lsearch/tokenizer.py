"""Lightweight Unicode-aware tokenizer with optional EN/DE stopword filtering."""

from __future__ import annotations

import re
import unicodedata

TOKEN_RE = re.compile(r"[a-z0-9äöüß]+", re.IGNORECASE)

EN_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
        "have", "in", "is", "it", "of", "on", "or", "that", "the", "this", "to",
        "was", "were", "will", "with", "we", "you", "can", "not", "but", "into",
    }
)

DE_STOPWORDS = frozenset(
    {
        "aber", "als", "am", "an", "auch", "auf", "aus", "bei", "bis", "das",
        "dem", "den", "der", "des", "die", "ein", "eine", "einem", "einen",
        "einer", "es", "für", "fur", "hat", "im", "in", "ist", "mit", "nach",
        "nicht", "oder", "sie", "sind", "so", "und", "von", "vor", "wie", "zu",
        "zum", "zur", "über", "uber", "wird", "werden",
    }
)

ALL_STOPWORDS = EN_STOPWORDS | DE_STOPWORDS


def normalize_text(text: str) -> str:
    """Normalize Unicode compatibility characters and fold to lowercase."""
    return unicodedata.normalize("NFKC", text).lower()


def tokenize(text: str, remove_stopwords: bool = True, min_len: int = 2) -> list[str]:
    """Extract lowercase alphanumeric tokens from English or German text."""
    normalized = normalize_text(text)
    tokens: list[str] = []
    for match in TOKEN_RE.finditer(normalized):
        tok = match.group(0)
        if len(tok) < min_len:
            continue
        if remove_stopwords and tok in ALL_STOPWORDS:
            continue
        tokens.append(tok)
    return tokens
