"""Unit tests for tokenizer, BM25 ranking, persistence, and snippet extraction."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lsearch.bm25 import BM25Index
from lsearch.snippets import extract_snippet
from lsearch.tokenizer import tokenize


class TestTokenizer(unittest.TestCase):
    def test_removes_en_and_de_stopwords(self) -> None:
        toks = tokenize("The lecture über Bayes und conditional probability")
        self.assertIn("lecture", toks)
        self.assertIn("bayes", toks)
        self.assertNotIn("the", toks)
        self.assertNotIn("über", toks)
        self.assertNotIn("und", toks)


class TestBM25Index(unittest.TestCase):
    def test_index_sample_notes_and_rank(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            with BM25Index(db) as idx:
                n = idx.index_directory(ROOT / "sample_notes")
                self.assertEqual(n, 3)

                hits = idx.search("bayes posterior probability")
                self.assertTrue(hits)
                self.assertIn("01_probability_bayes.md", hits[0].path)

                hits_c = idx.search("malloc buffer overflow valgrind")
                self.assertTrue(hits_c)
                self.assertIn("02_c_memory_pointers.md", hits_c[0].path)

    def test_reindex_replaces_instead_of_duplicating(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            with BM25Index(db) as idx:
                idx.add_document("note1.md", "# Alpha\nbayes theorem basics")
                idx.add_document("note1.md", "# Alpha Updated\npointers malloc free")
                stats = idx.corpus_stats()
                self.assertEqual(stats["documents"], 1)
                self.assertEqual(idx.search("bayes"), [])
                self.assertEqual(len(idx.search("malloc")), 1)

    def test_extract_snippet_highlights_term(self) -> None:
        text = "Intro paragraph before the important Bayes theorem explanation in lecture notes."
        snippet = extract_snippet(text, ["bayes"], window=60)
        self.assertIn("[Bayes]", snippet)


if __name__ == "__main__":
    unittest.main()
