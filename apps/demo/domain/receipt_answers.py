"""Match a spending question to the receipts the visitor can see.

The companion API totals every JSON file on the shared volume, including
other visitors' leftover extracts. Numbers on this page come from the same
catalog as the Your receipts list so the two cannot disagree.

Item questions (most or least expensive, or the price of a named line) use
those same line items. A bare "most expensive item" follows the receipt on
the review card when one is open, which is the sample just extracted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from domain.answer_text import (
    _category_answer,
    _named_item_answer,
    _named_item_source,
    _per_category_answer,
    _ranked_item_answer,
    _source_line,
    _total_answer,
)
from domain.catalog import _parse_date, merchant_name
from domain.items import (
    _SPEND_TOTAL,
    _is_item_price_question,
    _item_pool,
    _item_rank,
    _line_records,
    _matching_items,
)
from domain.questions import _MONTH_NAME
from domain.totals import (
    CATEGORIES,
    _category_rows,
    _descriptions,
    _top_line,
    _top_line_per_category,
)

_THIS_RECEIPT = re.compile(
    r"\bthis receipt\b|\bon this\b|\bthis one\b",
    re.IGNORECASE,
)
_DRINK_WORD = re.compile(r"\bdrinks?\b", re.IGNORECASE)


@dataclass
class CaseView:
    """What the answer card draws: the sentence, the figure, and its lines."""

    text: str
    source: str
    amount: float | None = None
    line_count: int = 0
    categories: list[dict[str, Any]] = field(default_factory=list)
    cited: list[str] = field(default_factory=list)


def answer_visible_question(
    question: str,
    receipts: list[dict[str, Any]],
    current: dict[str, Any] | None = None,
) -> tuple[str, str] | None:
    """Return (answer, source) from the visible catalog, or ``None`` if unmatched."""
    view = case_view(question, receipts, current)
    if view is None:
        return None
    return view.text, view.source


def case_view(
    question: str,
    receipts: list[dict[str, Any]],
    current: dict[str, Any] | None = None,
    lang: str = "en",
) -> CaseView | None:
    """Same answer as the sentence, plus the figure, bars, and cited lines.

    Story: match the question to the receipts on the page, then build the card.
    Steps:
        1. Scope to this receipt or the visible catalog, then to a named month.
        2. Try per-category, ranked item, named item, category, then total.
        3. Return the card, or None when the question does not match.
    """
    if not receipts:
        return None
    scoped, single = _scope(question, receipts, current)
    month = _MONTH_NAME.search(question)
    month_name = month.group(0).title() if month else None
    in_month = (
        [receipt for receipt in scoped if _month_matches(receipt, month_name)]
        if month_name
        else scoped
    )

    if _is_per_category(question):
        rows, count, amount = _category_rows(in_month)
        return CaseView(
            text=_per_category_answer(in_month, month_name, lang),
            source=_source_line(in_month, receipts, single, lang),
            amount=amount if count else None,
            line_count=count,
            categories=rows,
            cited=_top_line_per_category(in_month),
        )

    rank = _item_rank(question)
    if rank:
        pool, ranked_single = _item_pool(question, in_month, current, single, month_name)
        category = _named_category(question)
        records = _line_records(pool)
        if category:
            records = [record for record in records if record["category"] == category]
        text = _ranked_item_answer(
            records,
            rank=rank,
            month_name=month_name,
            single=ranked_single,
            category=category,
            lang=lang,
        )
        source = _source_line(pool, receipts, ranked_single, lang)
        if not records:
            return CaseView(text=text, source=source)
        target = max(record["price"] for record in records)
        if rank == "least":
            target = min(record["price"] for record in records)
        winners: list[str] = []
        for record in records:
            if record["price"] == target and record["description"] not in winners:
                winners.append(record["description"])
        return CaseView(
            text=text,
            source=source,
            amount=target,
            line_count=len(records),
            cited=winners,
        )

    if _is_item_price_question(question):
        matches = _matching_items(question, in_month)
        if matches:
            prices = {match["price"] for match in matches}
            amount = matches[0]["price"] if len(prices) == 1 else None
            return CaseView(
                text=_named_item_answer(matches, lang),
                source=_named_item_source(matches, in_month, receipts, single, lang),
                amount=amount,
                line_count=len(matches),
                cited=[str(matches[0]["description"])],
            )
        # No visible line was named. A category, or a bare total, keeps going.
        if _named_category(question) is None and _SPEND_TOTAL.search(question) is None:
            return CaseView(
                text=(
                    "Diese Position finde ich auf diesen Belegen nicht."
                    if lang == "de"
                    else "I couldn't find that item on these receipts."
                ),
                source=_source_line(in_month, receipts, single, lang),
            )

    category = _named_category(question)
    if category:
        rows, _count, _amount = _category_rows(in_month)
        named = [row for row in rows if row["name"] == category]
        cited = _descriptions(in_month, category)
        amount = named[0]["amount"] if named else 0.0
        return CaseView(
            text=_category_answer(category, in_month, month_name, single, lang),
            source=_source_line(in_month, receipts, single, lang),
            amount=amount if cited else None,
            line_count=len(cited),
            categories=named,
            cited=cited,
        )

    if _is_total_question(question):
        rows, count, amount = _category_rows(in_month)
        return CaseView(
            text=_total_answer(in_month, month_name, single, lang),
            source=_source_line(in_month, receipts, single, lang),
            amount=amount if count else None,
            line_count=count,
            categories=rows,
            cited=_top_line(in_month),
        )
    return None


def _scope(
    question: str,
    receipts: list[dict[str, Any]],
    current: dict[str, Any] | None,
) -> tuple[list[dict[str, Any]], bool]:
    """Limit to the on-screen receipt only when the visitor asked for it."""
    if current is None:
        return receipts, False
    if _THIS_RECEIPT.search(question):
        return [current], True
    current_merchant = merchant_name(current).lower()
    if current_merchant and current_merchant in question.lower():
        return [current], True
    return receipts, False


def _named_category(question: str) -> str | None:
    q = question.lower()
    if _DRINK_WORD.search(q):
        return "drinks"
    for name in CATEGORIES:
        if name == "drinks":
            continue
        if re.search(rf"\b{re.escape(name)}\b", q):
            return name
    return None


def _is_per_category(question: str) -> bool:
    q = question.lower()
    return "per category" in q or "by category" in q


def _is_total_question(question: str) -> bool:
    q = question.lower()
    return "how much" in q and _named_category(question) is None


def _month_matches(receipt: dict[str, Any], month_name: str) -> bool:
    parsed = _parse_date(str(receipt.get("date") or ""))
    return parsed is not None and parsed.strftime("%B") == month_name
