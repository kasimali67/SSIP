"""select_relevant (cut-off plus margin), same-document context, and the NOT_FOUND reply."""
from __future__ import annotations

from app.services.rag_engine import is_not_found_reply, select_relevant, with_same_source_context


def _m(source: str, distance: float) -> tuple[str, str, float]:
    return ("text", source, distance)


# Distances measured on 2026-12-10 for "What documents do I need to update my address in Aadhaar?"
AADHAAR = [_m("aadhaar-update", 0.196), _m("ration-card", 0.438), _m("pan-apply", 0.461), _m("voter-id", 0.544)]


def test_margin_keeps_only_the_clearly_best_document() -> None:
    assert [m[1] for m in select_relevant(AADHAAR, 0.75, 0.08)] == ["aadhaar-update"]


def test_close_runners_up_are_kept() -> None:
    hits = [_m("ration-card", 0.353), _m("ration-card-renewal", 0.411), _m("pan-apply", 0.469)]
    assert [m[1] for m in select_relevant(hits, 0.75, 0.08)] == ["ration-card", "ration-card-renewal"]


def test_without_margin_only_the_absolute_cut_off_applies() -> None:
    assert len(select_relevant(AADHAAR, 0.75, None)) == 4


def test_nothing_within_the_cut_off_returns_nothing() -> None:
    assert select_relevant([_m("voter-id", 0.912), _m("ration-card", 0.947)], 0.75, 0.08) == []


def test_same_document_chunks_are_added_as_context_only() -> None:
    # "How long does a ration card renewal take?": the chunk with the time was past the margin.
    hits = [("a", "renewal", 0.30), ("b", "renewal", 0.36), ("c", "ration-card", 0.40), ("d", "renewal", 0.45)]
    relevant = select_relevant(hits, 0.75, 0.08)
    assert [m[0] for m in relevant] == ["a", "b"]
    assert [m[0] for m in with_same_source_context(hits, relevant)] == ["a", "b", "d"]


def test_not_found_reply_is_recognised_exactly() -> None:
    assert is_not_found_reply("NOT_FOUND") and is_not_found_reply(" not_found. ")
    assert not is_not_found_reply("The NOT_FOUND rule does not apply: bring your Aadhaar card.")
