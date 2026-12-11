# Knowledge base: official public pages

Everything the assistant answers from. One markdown file per official page, in a folder per
service (`<service>/<host>--<name>.md`). Each file starts with front-matter: `title`,
`source_url`, `fetched_at` (UTC), `language` (scripts present, main first), `service`,
`publisher`, `sha256` (of the raw page as fetched).

The text is the page's own text with menus, scripts and layout removed; nothing is
paraphrased or added. Built by `backend/scripts/build_kb.py` from the raw pages that
`backend/scripts/fetch_sources.py` downloaded (raw files are not committed; see
`backend/data/sources/MANIFEST.tsv` for every URL, date, hash and robots.txt verdict, and
`docs/DECISIONS.md` for why each page was chosen or dropped).

| Service | Publisher | Page |
|---|---|---|
| aadhaar-update | uidai.gov.in | Updating Data on Aadhaar; List of Acceptable Documents (PDF) |
| pan-apply | incometax.gov.in | Instant e-PAN help; Instant e-PAN user manual |
| voter-id | voters.eci.gov.in, eci.gov.in | Form 6 guidelines (PDF); Electoral roll FAQ (PDF) |
| ration-card | ahmedabad.gujarat.gov.in | New ration card (Collectorate Ahmedabad, Gujarati) |
| income-certificate | ahmedabad.gujarat.gov.in | Income certificate (Gujarati) |
| domicile-certificate | ahmedabad.gujarat.gov.in | Domicile certificate (Gujarati) |
| caste-certificate | ahmedabad.gujarat.gov.in | SC/ST certificate (Gujarati) |
| non-creamy-layer | ahmedabad.gujarat.gov.in | Non-creamy layer certificate (Gujarati) |
| pension | ahmedabad.gujarat.gov.in | Social Security branch: IGNOAPS, widow pension, NFBS, Antyodaya |
| scholarship | scholarships.gov.in | NSP One-Time Registration FAQ; NSP student FAQ (PDFs) |

Not covered (no usable official page within the fetch rules): caste certificates for SEBC and
unreserved classes, ration-card renewal and changes, Gujarat state pension portals. The
assistant says "could not find this in the official rules" for those instead of guessing.

The Collectorate pages describe Ahmedabad district's procedure; other districts may differ.
