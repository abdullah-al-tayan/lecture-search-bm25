"""SQLite-backed inverted index and Okapi BM25 ranking."""

from __future__ import annotations

import math
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .tokenizer import tokenize

SUPPORTED_EXTS = frozenset({".md", ".txt", ".rst"})


@dataclass(frozen=True)
class SearchResult:
    doc_id: int
    path: str
    title: str
    score: float
    matched_terms: list[str]
    content: str


class BM25Index:
    """Persistent inverted index storing document stats and term postings in SQLite."""

    def __init__(
        self,
        db_path: str | Path = "lsearch_index.db",
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        self.db_path = Path(db_path)
        self.k1 = k1
        self.b = b
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                length INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS postings (
                term TEXT NOT NULL,
                doc_id INTEGER NOT NULL,
                tf INTEGER NOT NULL,
                PRIMARY KEY (term, doc_id),
                FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_postings_term ON postings(term);
            """
        )
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "BM25Index":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @staticmethod
    def _extract_title(path: Path, content: str) -> str:
        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                return stripped.lstrip("#").strip()
            if stripped:
                return stripped[:80]
        return path.stem

    def add_document(self, path: str | Path, content: str) -> int:
        """Insert or replace a single document and rebuild its term postings."""
        p = str(path)
        title = self._extract_title(Path(p), content)
        tokens = tokenize(content)
        tf_counts = Counter(tokens)

        existing = self.conn.execute(
            "SELECT id FROM documents WHERE path = ?",
            (p,),
        ).fetchone()
        if existing is not None:
            doc_id = int(existing["id"])
            self.conn.execute("DELETE FROM postings WHERE doc_id = ?", (doc_id,))
            self.conn.execute(
                "UPDATE documents SET title = ?, content = ?, length = ? WHERE id = ?",
                (title, content, len(tokens), doc_id),
            )
        else:
            cur = self.conn.execute(
                "INSERT INTO documents (path, title, content, length) VALUES (?, ?, ?, ?)",
                (p, title, content, len(tokens)),
            )
            doc_id = int(cur.lastrowid)

        self.conn.executemany(
            "INSERT INTO postings (term, doc_id, tf) VALUES (?, ?, ?)",
            [(term, doc_id, tf) for term, tf in tf_counts.items()],
        )
        self.conn.commit()
        return doc_id

    def index_directory(self, root_dir: str | Path) -> int:
        """Walk root_dir recursively and index supported plain-text/Markdown notes."""
        root = Path(root_dir)
        if not root.exists():
            raise FileNotFoundError(f"Directory not found: {root}")
        count = 0
        for file_path in sorted(root.rglob("*")):
            if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTS:
                continue
            try:
                content = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            self.add_document(file_path, content)
            count += 1
        return count

    def corpus_stats(self) -> dict[str, float | int]:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n_docs, COALESCE(AVG(length), 0.0) AS avgdl FROM documents"
        ).fetchone()
        vocab_row = self.conn.execute(
            "SELECT COUNT(DISTINCT term) AS vocab FROM postings"
        ).fetchone()
        return {
            "documents": int(row["n_docs"]),
            "unique_terms": int(vocab_row["vocab"]),
            "avg_doc_length": round(float(row["avgdl"]), 2),
        }

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        """Rank indexed documents for query using Okapi BM25."""
        q_terms = list(dict.fromkeys(tokenize(query)))
        if not q_terms:
            return []

        stats = self.corpus_stats()
        n_docs = int(stats["documents"])
        avgdl = float(stats["avg_doc_length"])
        if n_docs == 0 or avgdl == 0.0:
            return []

        scores: dict[int, float] = {}
        matched: dict[int, list[str]] = {}

        for term in q_terms:
            rows = self.conn.execute(
                """
                SELECT p.doc_id, p.tf, d.length
                FROM postings p
                JOIN documents d ON d.id = p.doc_id
                WHERE p.term = ?
                """,
                (term,),
            ).fetchall()
            df = len(rows)
            if df == 0:
                continue
            idf = math.log(((n_docs - df + 0.5) / (df + 0.5)) + 1.0)
            for row in rows:
                doc_id = int(row["doc_id"])
                tf = int(row["tf"])
                dl = int(row["length"])
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / avgdl))
                score = idf * ((tf * (self.k1 + 1.0)) / denom)
                scores[doc_id] = scores.get(doc_id, 0.0) + score
                matched.setdefault(doc_id, []).append(term)

        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        results: list[SearchResult] = []
        for doc_id, score in ranked:
            doc = self.conn.execute(
                "SELECT path, title, content FROM documents WHERE id = ?",
                (doc_id,),
            ).fetchone()
            if doc is None:
                continue
            results.append(
                SearchResult(
                    doc_id=doc_id,
                    path=str(doc["path"]),
                    title=str(doc["title"]),
                    score=round(score, 4),
                    matched_terms=matched[doc_id],
                    content=str(doc["content"]),
                )
            )
        return results
