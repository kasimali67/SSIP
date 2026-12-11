"""Turn the fetched official pages into clean markdown for the knowledge base (Phase 7).

Reads backend/data/sources/MANIFEST.tsv (written by fetch_sources.py) and the raw files next to it,
and writes backend/data/kb/<service>/<host>--<name>.md with front-matter:
    title, source_url, fetched_at, language, service, publisher, sha256
Nothing is paraphrased: the text is the page's own text with menus, scripts and layout removed.
Run from the repo root:
    backend/.venv/Scripts/python backend/scripts/build_kb.py
"""
from __future__ import annotations

import codecs
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup, Tag
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "backend" / "data" / "sources"
KB = ROOT / "backend" / "data" / "kb"

# Where the page's own content lives, per host (first match wins). Falls back to <main> / <body>.
CONTENT_SELECTORS: dict[str, tuple[str, ...]] = {
    "uidai.gov.in": ("div.item-page", "div#content", "main"),
    "incometax.gov.in": ("div.layout-content", "main"),
    "dcs-dof.gujarat.gov.in": ("div#content", "td.content", "div.content", "body"),
    "digitalgujarat.gov.in": ("div#ContentPlaceHolder1_divServiceDesc", "form", "body"),
    "sje.gujarat.gov.in": ("div.inner-page", "div.container", "main"),
    "morbi.nic.in": ("div#SkipContent", "main", "div#content"),
    # Gujarat Collectorate sites (showpage.aspx layout): the page text sits in div.editor_content.
    "ahmedabad.gujarat.gov.in": ("div.editor_content", "div#print_data"),
}
# Gov S3WaaS district sites (*.gujarat.gov.in, *.nic.in) share one layout.
S3WAAS = ("div#SkipContent", "div.entry-content", "main")
DROP_TAGS = ("script", "style", "noscript", "iframe", "svg", "form input", "nav", "header", "footer", "button", "select")
# Soft 404s and placeholders answer HTTP 200; never let them into the knowledge base.
NOT_CONTENT = re.compile(r"(page not found|under construction|something went wrong)", re.I)
DROP_CLASSES = re.compile(r"(breadcrumb|share|social|menu|navbar|skip|footer|header|sidebar|visually-hidden|sr-only|print|feedback|rating)", re.I)


def detect_language(text: str) -> str:
    counts = {"gu": 0, "hi": 0, "en": 0}
    for ch in text:
        code = ord(ch)
        if 0x0A80 <= code <= 0x0AFF:
            counts["gu"] += 1
        elif 0x0900 <= code <= 0x097F:
            counts["hi"] += 1
        elif ch.isascii() and ch.isalpha():
            counts["en"] += 1
    """Languages whose script makes up at least 20% of the letters, main one first (e.g. "en,hi")."""
    total = sum(counts.values()) or 1
    present = [lang for lang, count in sorted(counts.items(), key=lambda item: -item[1]) if count / total >= 0.2]
    return ",".join(present) or "en"


def tidy(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace(" ", " ").replace("​", "")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    out: list[str] = []
    for line in lines:
        if not line and out and not out[-1]:
            continue
        out.append(line)
    return "\n".join(out).strip()


def _pick_root(soup: BeautifulSoup, host: str) -> Tag:
    selectors = CONTENT_SELECTORS.get(host, S3WAAS)
    for selector in selectors:
        node = soup.select_one(selector)
        if isinstance(node, Tag) and len(node.get_text(strip=True)) > 80:
            return node
    body = soup.body
    return body if isinstance(body, Tag) else soup  # type: ignore[return-value]


def _cp1252_fallback(error: UnicodeError) -> tuple[str, int]:
    """Some pages are UTF-8 with stray Windows-1252 bytes (e.g. 0x92 for an apostrophe)."""
    assert isinstance(error, UnicodeDecodeError)
    bad = error.object[error.start:error.end]
    return bytes(bad).decode("cp1252", errors="replace"), error.end


codecs.register_error("cp1252fallback", _cp1252_fallback)


def html_to_markdown(raw: bytes, host: str) -> tuple[str, str]:
    soup = BeautifulSoup(raw.decode("utf-8", errors="cp1252fallback"), "html.parser")
    title = (soup.title.get_text(" ", strip=True) if soup.title else "").split("|")[0].strip()
    root = _pick_root(soup, host)
    for selector in DROP_TAGS:
        for node in root.select(selector):
            node.decompose()
    for node in list(root.find_all(True)):
        if not isinstance(node, Tag) or node.attrs is None:
            continue
        class_list = node.get("class") or []
        classes = " ".join(class_list) + " " + str(node.get("id") or "")
        if DROP_CLASSES.search(classes) or "hide" in class_list:
            node.decompose()

    lines: list[str] = []

    def walk(node: Tag) -> None:
        for child in node.children:
            if not isinstance(child, Tag):
                continue
            name = child.name or ""
            if re.fullmatch(r"h[1-6]", name):
                text = child.get_text(" ", strip=True)
                if text:
                    lines.extend(["", "#" * min(int(name[1]) + 1, 4) + " " + text, ""])
            elif name == "li":
                text = child.get_text(" ", strip=True)
                if text:
                    lines.append("- " + text)
            elif name == "tr":
                cells = [c.get_text(" ", strip=True) for c in child.find_all(["td", "th"])]
                cells = [c for c in cells if c]
                if cells:
                    lines.append("- " + " | ".join(cells))
            elif name in ("p", "dt", "dd", "pre", "blockquote"):
                text = child.get_text(" ", strip=True)
                if text:
                    lines.extend([text, ""])
            elif name == "a" and not child.find(True):
                continue  # bare links outside text are usually menus
            else:
                if child.find(["p", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "div", "table", "ul", "ol", "dl", "section"]):
                    walk(child)
                else:
                    text = child.get_text(" ", strip=True)
                    if text:
                        lines.extend([text, ""])

    walk(root)
    heading = root.find(["h1", "h2"])
    if isinstance(heading, Tag) and heading.get_text(strip=True):
        title = heading.get_text(" ", strip=True)
    return title, tidy("\n".join(lines))


def pdf_to_markdown(path: Path) -> tuple[str, str]:
    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    text = tidy("\n\n".join(pages))
    meta_title = ""
    if reader.metadata and reader.metadata.title:
        meta_title = str(reader.metadata.title).strip()
    first = next((line for line in text.splitlines() if len(line) > 8), "")
    return (meta_title if len(meta_title) > 8 else first[:120]), text


def front_matter(fields: dict[str, str]) -> str:
    body = "\n".join(f'{key}: "{value.replace(chr(34), chr(39))}"' for key, value in fields.items())
    return f"---\n{body}\n---\n"


def main() -> int:
    manifest = SOURCES / "MANIFEST.tsv"
    if not manifest.exists():
        print("No MANIFEST.tsv: run fetch_sources.py first.")
        return 2
    titles = load_titles()
    written = 0
    for line in manifest.read_text(encoding="utf-8").splitlines()[1:]:
        cols = line.split("\t")
        if len(cols) < 8 or not cols[1]:
            continue
        url, file, fetched_at, _status, _size, digest, _robots, service = cols[:8]
        note = cols[8] if len(cols) > 8 else ""
        if note.startswith("dropped"):
            print(f"dropped, not used: {url}")
            continue
        raw_path = SOURCES / file
        host = urlsplit(url).hostname or ""
        host = host.removeprefix("www.")
        if raw_path.suffix == ".pdf":
            title, text = pdf_to_markdown(raw_path)
        else:
            title, text = html_to_markdown(raw_path.read_bytes(), host)
        title = titles.get(url, title) or raw_path.stem
        if len(text) < 200:
            print(f"too little text, skipped: {url} ({len(text)} chars)")
            continue
        if NOT_CONTENT.search(text[:3000]):
            print(f"looks like an error or placeholder page, skipped: {url}")
            continue
        fields = {
            "title": title,
            "source_url": url,
            "fetched_at": fetched_at,
            "language": detect_language(text),
            "service": service,
            "publisher": host,
            "sha256": digest,
        }
        target = KB / service / f"{host}--{raw_path.stem}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(front_matter(fields) + f"\n# {title}\n\n{text}\n", encoding="utf-8")
        written += 1
        print(f"wrote {target.relative_to(ROOT).as_posix()} ({fields['language']}, {len(text)} chars)")
    print(f"{written} knowledge-base files written")
    return 0


def load_titles() -> dict[str, str]:
    """Optional readable English titles (TITLES.tsv: url<TAB>title), so source chips read well."""
    path = SOURCES / "TITLES.tsv"
    if not path.exists():
        return {}
    titles: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "\t" in line and not line.startswith("#"):
            url, title = line.split("\t", 1)
            titles[url.strip()] = title.strip()
    return titles


if __name__ == "__main__":
    sys.exit(main())
