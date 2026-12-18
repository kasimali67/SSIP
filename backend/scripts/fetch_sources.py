"""Fetch the official public pages for the knowledge base (Phase 7), politely.

Rules enforced here (Phase 7 knowledge-base fetch):
- only official government hosts (*.gov.in, *.nic.in);
- robots.txt is read first with the same user agent; a page it disallows is skipped,
  and a robots.txt that cannot be read (other than 404) counts as "not allowed";
- at most 25 pages; one request (robots.txt included) every 5 seconds;
- a descriptive user agent with no personal details; no cookies, no login, no forms.

Raw files go to backend/data/sources/<host>/<name>.<html|pdf>. One line per page is written
to backend/data/sources/MANIFEST.tsv (url, file, fetched_at UTC, HTTP status, bytes, sha256,
robots verdict, service, note). A page marked `dropped` (not the requested page, e.g. a soft 404)
stays in the manifest with its reason and is not used for the knowledge base. Raw files are not
committed (git-ignored); the manifest keeps url and sha256. Run from the repo root:
    backend/.venv/Scripts/python backend/scripts/fetch_sources.py
Pages already fetched are kept unless --refresh is given.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "backend" / "data" / "sources"
MANIFEST = SOURCES / "MANIFEST.tsv"
USER_AGENT = "EnigmaDoc-SSIP-PoC/1.0 (academic proof of concept; reads public procedure pages once)"
DELAY_SECONDS = 5.0
MAX_PAGES = 25
MAX_BYTES = 15 * 1024 * 1024
OFFICIAL_HOST = re.compile(r"(^|\.)(gov\.in|nic\.in)$")


@dataclass(frozen=True)
class Page:
    name: str      # file stem, unique per host
    service: str   # service id in the app
    url: str
    dropped: str = ""  # reason, when a fetched page turned out not to be the requested page


SOFT_404 = "dropped: the site answered 200 with its 'Page Not Found' page"
UNDER_CONSTRUCTION = "dropped: the site answered 200 with 'This Page is under construction'"
JS_SHELL = "dropped: the page is filled in by JavaScript; the HTML has no scheme text"

PAGES: tuple[Page, ...] = (
    Page("updating-data-on-aadhaar", "aadhaar-update", "https://uidai.gov.in/en/updating-data-on-aadhaar"),
    Page("list-of-supporting-documents", "aadhaar-update", "https://uidai.gov.in/images/commdoc/List_of_Supporting_Document_for_Aadhaar_Enrolment_and_Update.pdf"),
    Page("instant-e-pan", "pan-apply", "https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/instant-e-pan"),
    Page("instant-e-pan-user-manual", "pan-apply", "https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/instant-e-pan/instant-UM"),
    Page("form-6-guidelines", "voter-id", "https://voters.eci.gov.in/guidelines/Form-6_en.pdf"),
    Page("electoral-roll-faq", "voter-id", "https://www.eci.gov.in/Documents/Final-ER-FAQ.pdf"),
    Page("ration-card-faq", "ration-card", "https://dcs-dof.gujarat.gov.in/ration-card.htm", SOFT_404),
    Page("citizen-charter", "ration-card", "https://dcs-dof.gujarat.gov.in/citizen-charter-eng.htm", SOFT_404),
    Page("application-forms", "ration-card", "https://dcs-dof.gujarat.gov.in/application-forms.htm", SOFT_404),
    Page("income-certificate-service-63", "income-certificate", "https://www.digitalgujarat.gov.in/Citizen/ServiceDescription.aspx?ServiceID=63", UNDER_CONSTRUCTION),
    Page("income-certificate", "income-certificate", "https://ahmedabad.gujarat.gov.in/salary-certificate"),
    Page("caste-certificate", "caste-certificate", "https://morbi.nic.in/service/caste-certificate/"),
    Page("sc-st-certificate", "caste-certificate", "https://collectorgandhinagar.gujarat.gov.in/sc-st-certificate"),
    Page("unreserved-class-certificate", "caste-certificate", "https://collectorvadodara.gujarat.gov.in/binanamat-certificate"),
    Page("domicile-certificate", "domicile-certificate", "https://ahmedabad.gujarat.gov.in/domicil-certificate-issue"),
    Page("domicile-certificate", "domicile-certificate", "https://morbi.nic.in/service/domicile-certificate/"),
    Page("non-creamy-layer-service-82", "non-creamy-layer", "https://www.digitalgujarat.gov.in/Citizen/ServiceDescription.aspx?ServiceID=82", UNDER_CONSTRUCTION),
    Page("non-creamy-layer-certificate", "non-creamy-layer", "https://surat.gujarat.gov.in/non-crimilayer-certificate"),
    Page("old-age-pension-2208", "pension", "https://sje.gujarat.gov.in/dsd/Schemes/2208?lang=english"),
    Page("otr-faq", "scholarship", "https://scholarships.gov.in/public/FAQ/OTR%20FAQ%20v1.4.pdf"),
    Page("nsp-student-faq", "scholarship", "https://scholarships.gov.in/public/FAQ/FAQ_NSP2.0_Students_Ver3_Updated.pdf"),
    # Replacements (2026-12-11), one per topic whose first source was unusable or skipped.
    Page("new-ration-card", "ration-card", "https://ahmedabad.gujarat.gov.in/new-ration-card"),
    Page("sc-st-certificate", "caste-certificate", "https://ahmedabad.gujarat.gov.in/sc-st-certificate"),
    Page("non-creamy-layer-certificate", "non-creamy-layer", "https://ahmedabad.gujarat.gov.in/non-crimilayer-certificate"),
    Page("nsap-ignoaps", "pension", "https://www.myscheme.gov.in/schemes/nsap-ignoaps", JS_SHELL),
    Page("social-security", "pension", "https://ahmedabad.gujarat.gov.in/social-security"),
)


class Throttle:
    def __init__(self, delay: float) -> None:
        self.delay = delay
        self.last = 0.0

    def wait(self) -> None:
        gap = time.monotonic() - self.last
        if gap < self.delay:
            time.sleep(self.delay - gap)
        self.last = time.monotonic()


def host_dir(host: str) -> str:
    return host.removeprefix("www.")


def robots_for(client: httpx.Client, throttle: Throttle, origin: str) -> RobotFileParser | None:
    """None means robots.txt could not be read, so nothing on that host is fetched."""
    parser = RobotFileParser()
    throttle.wait()
    try:
        response = client.get(f"{origin}/robots.txt")
    except httpx.HTTPError as exc:
        print(f"  robots.txt unreachable for {origin}: {type(exc).__name__}")
        return None
    if response.status_code == 404 or response.status_code == 410:
        parser.parse([])  # no robots.txt: everything allowed
        return parser
    if response.status_code != 200:
        print(f"  robots.txt for {origin} returned {response.status_code}; treated as not allowed")
        return None
    parser.parse(response.text.splitlines())
    return parser


def extension(content_type: str, url: str) -> str | None:
    if "pdf" in content_type or url.lower().endswith(".pdf"):
        return "pdf"
    if "html" in content_type:
        return "html"
    return None


SKIP_VERDICTS = ("robots-unreadable", "disallowed")


def _robots_verdict(row: str) -> str:
    cols = row.split("\t")
    return cols[6] if len(cols) > 6 else ""


def _note(row: str) -> str:
    cols = row.split("\t")
    return cols[8] if len(cols) > 8 else ""


def _with_note(row: str, note: str) -> str:
    cols = (row.split("\t") + [""] * 9)[:9]
    cols[8] = note
    return "\t".join(cols)


def main() -> int:
    args = argparse.ArgumentParser()
    args.add_argument("--refresh", action="store_true", help="fetch again even if the file exists")
    refresh = args.parse_args().refresh

    for page in PAGES:
        host = urlsplit(page.url).hostname or ""
        if urlsplit(page.url).scheme != "https" or not OFFICIAL_HOST.search(host):
            print(f"Not an official https host: {page.url}")
            return 2

    SOURCES.mkdir(parents=True, exist_ok=True)
    rows: dict[str, str] = {}
    if MANIFEST.exists():
        for line in MANIFEST.read_text(encoding="utf-8").splitlines()[1:]:
            if line.strip():
                rows[line.split("\t", 1)[0]] = line

    # The limit counts pages that were requested or may be requested now; a page skipped
    # because of robots.txt was never requested. A retry of the same URL is the same page.
    requested = [p for p in PAGES if _robots_verdict(rows.get(p.url, "")) not in SKIP_VERDICTS]
    if len(requested) > MAX_PAGES:
        print(f"Too many pages: {len(requested)} > {MAX_PAGES}")
        return 2

    throttle = Throttle(DELAY_SECONDS)
    robots: dict[str, RobotFileParser | None] = {}
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.1"}
    with httpx.Client(headers=headers, timeout=40.0, follow_redirects=True) as client:
        for page in PAGES:
            parts = urlsplit(page.url)
            origin = f"{parts.scheme}://{parts.netloc}"
            folder = SOURCES / host_dir(parts.hostname or "")
            existing = list(folder.glob(f"{page.name}.*")) if folder.exists() else []
            existing = [p for p in existing if p.suffix in (".html", ".pdf")]
            if page.dropped and page.url in rows:
                rows[page.url] = _with_note(rows[page.url], page.dropped)
                print(f"drop  {page.url}")
                continue
            if existing and not refresh and page.url in rows:
                print(f"keep  {page.url}")
                continue
            if not refresh and _robots_verdict(rows.get(page.url, "")) in SKIP_VERDICTS:
                print(f"skip  {page.url} (robots verdict already recorded)")
                continue
            if origin not in robots:
                robots[origin] = robots_for(client, throttle, origin)
            parser = robots[origin]
            if parser is None or not parser.can_fetch(USER_AGENT, page.url):
                verdict = "robots-unreadable" if parser is None else "disallowed"
                print(f"skip  {page.url} ({verdict})")
                rows[page.url] = "\t".join([page.url, "", "", "", "", "", verdict, page.service])
                continue
            throttle.wait()
            fetched_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
            try:
                response = client.get(page.url)
            except httpx.HTTPError as exc:
                print(f"fail  {page.url}: {type(exc).__name__}")
                rows[page.url] = "\t".join([page.url, "", fetched_at, "error", "", "", "allowed", page.service])
                continue
            # A redirect must stay on an official host.
            final_host = response.url.host or ""
            if not OFFICIAL_HOST.search(final_host):
                print(f"skip  {page.url} (redirected off official host to {final_host})")
                continue
            ext = extension(response.headers.get("content-type", ""), str(response.url))
            body = response.content
            if response.status_code != 200 or ext is None or len(body) > MAX_BYTES:
                reason = f"status {response.status_code}" if response.status_code != 200 else (
                    "unsupported type" if ext is None else "too large")
                print(f"fail  {page.url} ({reason})")
                rows[page.url] = "\t".join([page.url, "", fetched_at, str(response.status_code), str(len(body)), "", "allowed", page.service])
                continue
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / f"{page.name}.{ext}"
            target.write_bytes(body)
            digest = hashlib.sha256(body).hexdigest()
            relative = target.relative_to(SOURCES).as_posix()
            rows[page.url] = "\t".join([page.url, relative, fetched_at, "200", str(len(body)), digest, "allowed", page.service])
            print(f"saved {relative} ({len(body)} bytes)")

    header = "url\tfile\tfetched_at_utc\tstatus\tbytes\tsha256\trobots\tservice\tnote"
    ordered = [rows[p.url] for p in PAGES if p.url in rows]
    MANIFEST.write_text(header + "\n" + "\n".join(ordered) + "\n", encoding="utf-8")
    saved = sum(1 for line in ordered if line.split("\t")[1] and not _note(line))
    print(f"{saved} usable pages saved; {len(requested)} of {MAX_PAGES} pages requested in total; "
          f"manifest: {MANIFEST.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
