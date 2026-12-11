"""Search a saved HTML file's raw source, including script data, for a word.

Prints each <script> tag's id/type and length, then up to --hits matches of the word with
--context characters around each. Useful to see whether a JavaScript-rendered page carries
its text in embedded data. Run from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/find_in_html.py <file.html> <word>
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path)
    parser.add_argument("word")
    parser.add_argument("--hits", type=int, default=5)
    parser.add_argument("--context", type=int, default=200)
    args = parser.parse_args()
    raw = args.path.read_bytes().decode("utf-8", errors="replace")
    soup = BeautifulSoup(raw, "html.parser")
    for script in soup.find_all("script"):
        body = script.string or ""
        print(f"script id={script.get('id')} type={script.get('type')} src={script.get('src')} len={len(body)}")
    matches = list(re.finditer(re.escape(args.word), raw, re.IGNORECASE))
    print(f"{len(matches)} matches for {args.word!r}")
    for match in matches[: args.hits]:
        start = max(0, match.start() - args.context)
        print("...", raw[start : match.end() + args.context].replace("\n", " "), "...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
