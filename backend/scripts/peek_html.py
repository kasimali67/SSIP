"""Print the visible text of saved HTML files, for a quick look at fetched pages.

For each path: strips <script> and <style>, collapses whitespace, and prints
"===== <path> <length>" followed by the first N characters (--chars, default 2000).
Run from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/peek_html.py backend/data/sources/<file>.html ...
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup


def visible_text(raw: bytes) -> str:
    soup = BeautifulSoup(raw.decode("utf-8", errors="replace"), "html.parser")
    for node in soup(["script", "style"]):
        node.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path, help="HTML files to show")
    parser.add_argument("--chars", type=int, default=2000, help="characters to print per file")
    args = parser.parse_args()
    status = 0
    for path in args.paths:
        try:
            text = visible_text(path.read_bytes())
        except OSError as exc:
            print(f"===== {path} (cannot read: {exc.strerror})")
            status = 1
            continue
        print(f"===== {path} {len(text)}")
        print(text[: args.chars])
    return status


if __name__ == "__main__":
    sys.exit(main())
