"""Allow `python -m lsearch` execution."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
