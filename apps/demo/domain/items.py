"""Item questions: most or least expensive lines, and the price of a named line."""

from __future__ import annotations

import re
from typing import Any

from domain.catalog import _lines, merchant_name

_MOST_ITEM = re.compile(
    r"\b(?:most expensive|highest priced|highest price|priciest|costliest)\b",
    re.IGNORECASE,
)
_LEAST_ITEM = re.compile(
    r"\b(?:least expensive|cheapest|lowest priced|lowest price)\b",
    re.IGNORECASE,
)
_ACROSS_RECEIPTS = re.compile(
    r"\b(?:across|all|every|each)\b(?:\s+\w+){0,4}\s+receipts?\b",
    re.IGNORECASE,
)
# "How much did the sourdough loaf cost?" — not a basket total.
_ITEM_PRICE = re.compile(
    r"\b(?:"
    r"how much (?:did|does|do|was|is|were|for) (?:the |a |an )?"
    r"|price of (?:the |a |an )?"
    r"|cost of (?:the |a |an )?"
    r"|paid for (?:the |a |an )?"
    r"|what did .+? cost"
    r")",
    re.IGNORECASE,
)
# Basket words. If the question also names a visible line, that line still wins.
_SPEND_TOTAL = re.compile(
    r"\b(?:my total|total|paid|pay|spent|spend)\b",
    re.IGNORECASE,
)


def _item_rank(question: str) -> str | None:
    """``most`` or ``least`` when the visitor is asking about a line item."""
    most = _MOST_ITEM.search(question)
    least = _LEAST_ITEM.search(question)
    if most and least:
        return "most" if most.start() < least.start() else "least"
    if most:
        return "most"
    if least:
        return "least"
    return None


def _item_pool(
    question: str,
    in_month: list[dict[str, Any]],
    current: dict[str, Any] | None,
    single: bool,
    month_name: str | None,
) -> tuple[list[dict[str, Any]], bool]:
    """Receipts for a most/least question.

    The open review card is the sample the visitor just extracted, so a bare
    "most expensive item" answers from that receipt. A month name, an explicit
    "this receipt", or "across all receipts" keeps the wider set.
    """
    widened = bool(month_name) or _ACROSS_RECEIPTS.search(question) is not None
    if single or widened or current is None:
        return in_month, single
    return [current], True


def _is_item_price_question(question: str) -> bool:
    """Price wording, including pay or spend that may still name a line."""
    return _ITEM_PRICE.search(question) is not None or _SPEND_TOTAL.search(question) is not None


def _line_records(receipts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for receipt in receipts:
        for item in _lines(receipt):
            description = str(item.get("description") or "").strip()
            if not description:
                continue
            try:
                price = round(float(item.get("price")), 2)
            except (TypeError, ValueError):
                continue
            records.append(
                {
                    "description": description,
                    "price": price,
                    "category": str(item.get("category") or "").strip().lower(),
                    "merchant": merchant_name(receipt),
                    "receipt": receipt,
                }
            )
    return records


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _needles(description: str) -> list[str]:
    """Full name, plus the name without a trailing pack size (``1L``)."""
    full = _norm(description)
    if not full:
        return []
    trimmed = re.sub(r"\s+\d+[a-z]*$", "", full).strip()
    if trimmed and trimmed != full:
        return [full, trimmed]
    return [full]


def _matching_items(question: str, receipts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Line items whose description appears in the question. Longest name wins."""
    norm_q = f" {_norm(question)} "
    records = _line_records(receipts)
    best: tuple[int, str] | None = None
    for record in records:
        for needle in _needles(record["description"]):
            if len(needle) < 3:
                continue
            if f" {needle} " in norm_q and (best is None or len(needle) > best[0]):
                best = (len(needle), _norm(record["description"]))
    if best is None:
        return []
    return [record for record in records if _norm(record["description"]) == best[1]]
