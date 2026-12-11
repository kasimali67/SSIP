"""Blended retrieval: dense (multilingual embedding) ranking plus a keyword signal.

The embedding model matches meaning well inside one language, but a short Hindi question
about a Gujarati-only page ("नॉन क्रीमी लेयर") or an English word for a Gujarati title
("domicile" vs "ડોમીસાઈલ") can rank a wrong page first. Service names are a reliable keyword
signal in all three languages, so:

1. the retriever returns a wider candidate pool (CANDIDATE_POOL, dense order);
2. when the question names a service, that service's chunks get KEYWORD_BONUS subtracted
   from their cosine distance;
3. the re-ranked top-k then go through the usual thresholds (RAG_MAX_DISTANCE, margin).

Chunks are matched to a service through their source id `kb/<service>/<file>.md`, which is
the same for the local index and pgvector. Questions that name no service are untouched.

Hindi and Gujarati keywords: TODO native review.
"""
from __future__ import annotations

import re
from collections.abc import Sequence

from app.services.retrieval.base import RetrievedChunk

KEYWORD_BONUS = 0.15
CANDIDATE_POOL = 25

# Lower-case keywords per service id. Latin ones match whole words; Indic ones match as
# substrings (Gujarati/Hindi attach case endings to the word, e.g. "આધારમાં").
SERVICE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ration-card": ("ration card", "ration", "राशन", "રેશન"),
    "pan-apply": ("pan", "e-pan", "pan card", "पैन", "પાન કાર્ડ", "પાનકાર્ડ"),
    "aadhaar-update": ("aadhaar", "aadhar", "uidai", "आधार", "આધાર"),
    "voter-id": ("voter", "electoral roll", "form 6", "epic", "मतदाता", "वोटर", "मतदार", "મતદાર", "વોટર"),
    "income-certificate": ("income certificate", "आय प्रमाण", "इनकम सर्टिफिकेट", "આવકનો દાખલો", "આવકનું પ્રમાણપત્ર", "આવક અંગેનું"),
    "domicile-certificate": ("domicile", "अधिवास", "डोमिसाइल", "मूल निवास", "ડોમીસાઈલ", "ડોમિસાઇલ", "અધિવાસ"),
    "caste-certificate": ("caste", "sc/st", "scheduled caste", "scheduled tribe", "जाति प्रमाण", "अनुसूचित", "જાતિનું પ્રમાણપત્ર", "જાતિ પ્રમાણપત્ર", "અનુસૂચિત", "અનુસુચિત"),
    "non-creamy-layer": ("creamy", "non creamy", "non-creamy", "क्रीमी", "क्रिमी", "ક્રીમી", "ક્રિમી"),
    "pension": ("pension", "ignoaps", "पेंशन", "पेन्शन", "પેન્શન", "પેંશન"),
    "scholarship": ("scholarship", "nsp", "one-time registration", "otr", "छात्रवृत्ति", "स्कॉलरशिप", "શિષ્યવૃત્તિ", "સ્કોલરશીપ", "સ્કોલરશિપ"),
}


# One line added to every knowledge-base chunk (chunking.py), so the embedding of a
# Gujarati-only page also carries the service name in English and Hindi, and vice versa.
SERVICE_LABELS: dict[str, str] = {
    "ration-card": "Ration card · राशन कार्ड · રેશન કાર્ડ",
    "pan-apply": "PAN card · पैन कार्ड · પાન કાર્ડ",
    "aadhaar-update": "Aadhaar update · आधार अपडेट · આધાર અપડેટ",
    "voter-id": "Voter ID card · मतदाता पहचान पत्र · મતદાર ઓળખપત્ર",
    "income-certificate": "Income certificate · आय प्रमाण पत्र · આવકનો દાખલો",
    "domicile-certificate": "Domicile certificate · अधिवास प्रमाण पत्र · ડોમીસાઈલ પ્રમાણપત્ર",
    "caste-certificate": "Caste certificate (SC/ST) · जाति प्रमाण पत्र · જાતિનું પ્રમાણપત્ર",
    "non-creamy-layer": "Non-creamy layer certificate · नॉन क्रीमी लेयर प्रमाण पत्र · નોન ક્રીમીલેયર પ્રમાણપત્ર",
    "pension": "Pension schemes · पेंशन योजना · પેન્શન યોજના",
    "scholarship": "Scholarship (National Scholarship Portal) · छात्रवृत्ति · શિષ્યવૃત્તિ",
}


def _is_latin(keyword: str) -> bool:
    return all(ord(ch) < 0x0900 for ch in keyword)


_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    service: [
        re.compile(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])" if _is_latin(word) else re.escape(word))
        for word in words
    ]
    for service, words in SERVICE_KEYWORDS.items()
}


def services_named(question: str) -> set[str]:
    text = question.lower()
    return {service for service, patterns in _PATTERNS.items() if any(p.search(text) for p in patterns)}


def service_of(source: str) -> str:
    """`kb/<service>/<file>.md` -> service; anything else (fixtures, old notes) -> ""."""
    parts = source.split("/")
    return parts[1] if len(parts) >= 3 and parts[0] == "kb" else ""


def blend(question: str, candidates: Sequence[RetrievedChunk], k: int) -> list[RetrievedChunk]:
    """Re-rank dense candidates with the keyword signal; returns the top k by blended distance."""
    named = services_named(question)
    if not named:
        return list(candidates)[:k]
    rescored = [
        chunk._replace(distance=max(0.0, float(chunk[2]) - KEYWORD_BONUS))
        if isinstance(chunk, RetrievedChunk) and service_of(str(chunk[1])) in named
        else chunk
        for chunk in candidates
    ]
    # Stable sort: equal distances keep the dense order.
    return sorted(rescored, key=lambda chunk: float(chunk[2]))[:k]
