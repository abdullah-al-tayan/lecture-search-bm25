# lecture-search-bm25

Offline search engine for Markdown and plain-text lecture notes, built with Python's standard library and SQLite. I wanted a quick way to search my JKU notes by relevance without sending files to a cloud API or running heavy vector-database dependencies.

## Features

- Recursive indexing of `.md`, `.txt`, and `.rst` files with automatic re-indexing (updating a note replaces its old postings cleanly).
- Unicode-normalized tokenization with light English and German stopword filtering.
- Okapi BM25 ranking (`k1=1.5`, `b=0.75`) stored in a single local SQLite inverted index.
- Context snippets highlighting matched query terms.
- Plain text or `--json` output for scripting.

## Quick start

Requires Python 3.10 or newer. Zero external dependencies.

```bash
PYTHONPATH=src python3 -m lsearch index sample_notes
PYTHONPATH=src python3 -m lsearch search "bayes probability" --top 3
PYTHONPATH=src python3 -m lsearch search "malloc buffer" --json
PYTHONPATH=src python3 -m lsearch stats
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m lsearch index sample_notes
python -m lsearch search "bm25 inverted index"
```

## Project layout

- `src/lsearch/tokenizer.py`: NFKC lowercase tokenizer and EN/DE stopword lists.
- `src/lsearch/bm25.py`: SQLite schema (`documents` + `postings`), directory indexer, and BM25 scoring.
- `src/lsearch/snippets.py`: sliding window snippet builder with bracket highlights.
- `src/lsearch/cli.py`: `index`, `search`, and `stats` CLI subcommands.
- `sample_notes/`: 3 short synthetic study notes for testing.
- `tests/test_bm25.py`: `unittest` checks for tokenization, ranking, re-indexing, and snippets.

## Running tests

```bash
python3 -m unittest discover -s tests -v
```

## Known limitations and lessons learned

- Exact token matching only: no stemming yet (so searching `pointer` will not match `pointers`). Simple suffix rules or FTS5 comparison are good next steps.
- I initially added `tf` updates without clearing old postings on re-index, which left stale keywords returning hits after a note was edited. Now `add_document` deletes prior postings before inserting new ones.
- Does not parse PDFs yet; converting slides to `.md`/`.txt` first works best.
