"""Command-line interface for lecture-search-bm25."""

from __future__ import annotations

import argparse
import json
import sys

from .bm25 import BM25Index
from .snippets import extract_snippet


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="lsearch",
        description="Index local Markdown/text study notes and search them offline with BM25.",
    )
    p.add_argument("--db", default="lsearch_index.db", help="Path to SQLite index database")
    sub = p.add_subparsers(dest="command", required=True)

    sp_idx = sub.add_parser("index", help="Index all .md/.txt/.rst notes under a folder")
    sp_idx.add_argument("folder", help="Directory containing study notes")

    sp_search = sub.add_parser("search", help="Run a ranked BM25 search query")
    sp_search.add_argument("query", help="Search keywords")
    sp_search.add_argument("--top", type=int, default=5, help="Max results (default: 5)")
    sp_search.add_argument("--json", action="store_true", help="Output JSON instead of text")

    sub.add_parser("stats", help="Show index document and vocabulary counts")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    with BM25Index(args.db) as idx:
        if args.command == "index":
            count = idx.index_directory(args.folder)
            stats = idx.corpus_stats()
            print(f"Indexed {count} file(s). Corpus: {stats['documents']} docs, {stats['unique_terms']} terms.")
            return 0

        if args.command == "stats":
            print(json.dumps(idx.corpus_stats(), indent=2))
            return 0

        if args.command == "search":
            hits = idx.search(args.query, top_k=args.top)
            if args.json:
                payload = [
                    {
                        "title": h.title,
                        "path": h.path,
                        "score": h.score,
                        "matched_terms": h.matched_terms,
                        "snippet": extract_snippet(h.content, h.matched_terms),
                    }
                    for h in hits
                ]
                print(json.dumps(payload, indent=2, ensure_ascii=False))
                return 0
            if not hits:
                print("No matching notes found.")
                return 0
            for rank, h in enumerate(hits, start=1):
                snippet = extract_snippet(h.content, h.matched_terms)
                print(f"{rank}. {h.title} (score={h.score})")
                print(f"   file: {h.path}")
                print(f"   {snippet}\n")
            return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
