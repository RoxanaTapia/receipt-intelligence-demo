"""Answers from the receipts the visitor can see — seeds plus this session.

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
from datetime import date
from typing import Any

from app.domain.money import format_money
from app.domain.questions import _MONTH_NAME

CATEGORIES = ("snacks", "household", "drinks", "food")
_CATEGORY_ORDER = ("food", "drinks", "household", "snacks")
_THIS_RECEIPT = re.compile(
    r"\bthis receipt\b|\bon this\b|\bthis one\b",
    re.IGNORECASE,
)
_DRINK_WORD = re.compile(r"\bdrinks?\b", re.IGNORECASE)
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


def short_date(value: str, lang: str = "en") -> str:
    """``2026-08-15`` → ``Aug 15`` — compact, no year."""
    parsed = _parse_date(value)
    if parsed is None:
        return value
    if lang == "de":
        months = (
            "Jan.",
            "Feb.",
            "März",
            "Apr.",
            "Mai",
            "Juni",
            "Juli",
            "Aug.",
            "Sept.",
            "Okt.",
            "Nov.",
            "Dez.",
        )
        return f"{parsed.day}. {months[parsed.month - 1]}"
    return f"{parsed.strftime('%b')} {parsed.day}"


def merchant_name(receipt: dict[str, Any]) -> str:
    return str(receipt.get("merchant") or "this receipt").strip() or "this receipt"


def receipt_list_rows(
    examples: list[Any],
    live_imports: list[Any],
) -> list[dict[str, Any]]:
    """Rows for the Your receipts list. Session live imports are just-added."""
    rows: list[dict[str, Any]] = []
    for item in examples:
        rows.append(_list_row(item.receipt, just_added=False))
    for item in live_imports:
        rows.append(_list_row(item.receipt, just_added=True))
    return rows


def catalog_payloads(examples: list[Any], live_imports: list[Any]) -> list[dict[str, Any]]:
    """Receipt dicts in the same order as the Your receipts list."""
    return [item.receipt for item in examples] + [item.receipt for item in live_imports]


def category_totals(receipt: dict[str, Any]) -> dict[str, float]:
    """Sum line prices per category on one receipt."""
    totals: dict[str, float] = {}
    for item in _lines(receipt):
        name = str(item.get("category") or "").strip().lower()
        if not name:
            continue
        totals[name] = round(totals.get(name, 0.0) + float(item.get("price") or 0), 2)
    return totals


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


def story_date(value: str, lang: str = "en") -> str:
    """``2026-08-15`` → ``15 Aug 2026`` for the receipt cards."""
    parsed = _parse_date(value)
    if parsed is None:
        return value
    if lang == "de":
        months = (
            "Jan.",
            "Feb.",
            "März",
            "Apr.",
            "Mai",
            "Juni",
            "Juli",
            "Aug.",
            "Sept.",
            "Okt.",
            "Nov.",
            "Dez.",
        )
        return f"{parsed.day}. {months[parsed.month - 1]} {parsed.year}"
    return f"{parsed.day} {parsed.strftime('%b')} {parsed.year}"


def _category_rows(
    receipts: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int, float]:
    """Category totals, how many lines were added, and the grand total."""
    totals: dict[str, float] = {}
    count = 0
    for receipt in receipts:
        for item in _lines(receipt):
            name = str(item.get("category") or "").strip().lower()
            if not name:
                continue
            try:
                price = float(item.get("price") or 0)
            except (TypeError, ValueError):
                continue
            totals[name] = round(totals.get(name, 0.0) + price, 2)
            count += 1
    order = [name for name in _CATEGORY_ORDER if name in totals]
    extras = [name for name in sorted(totals) if name not in order]
    grand = round(sum(totals.values()), 2)
    rows: list[dict[str, Any]] = []
    for name in [*order, *extras]:
        amount = totals[name]
        share = round(amount / grand * 100, 1) if grand else 0.0
        rows.append({"name": name, "amount": amount, "share": share})
    return rows, count, grand


def _descriptions(receipts: list[dict[str, Any]], category: str | None = None) -> list[str]:
    seen: list[str] = []
    for receipt in receipts:
        for item in _lines(receipt):
            name = str(item.get("category") or "").strip().lower()
            if category and name != category:
                continue
            description = str(item.get("description") or "").strip()
            if description and description not in seen:
                seen.append(description)
    return seen


def _top_line_per_category(receipts: list[dict[str, Any]]) -> list[str]:
    """One cited line per category: the highest price in that category."""
    best: dict[str, tuple[float, str]] = {}
    for receipt in receipts:
        for item in _lines(receipt):
            name = str(item.get("category") or "").strip().lower()
            description = str(item.get("description") or "").strip()
            if not name or not description:
                continue
            try:
                price = float(item.get("price") or 0)
            except (TypeError, ValueError):
                continue
            current = best.get(name)
            if current is None or price > current[0]:
                best[name] = (price, description)
    cited: list[str] = []
    for name in list(_CATEGORY_ORDER) + sorted(best):
        if name not in best:
            continue
        description = best[name][1]
        if description not in cited:
            cited.append(description)
    return cited


def _top_line(receipts: list[dict[str, Any]]) -> list[str]:
    best: tuple[float, str] | None = None
    for receipt in receipts:
        for item in _lines(receipt):
            description = str(item.get("description") or "").strip()
            if not description:
                continue
            try:
                price = float(item.get("price") or 0)
            except (TypeError, ValueError):
                continue
            if best is None or price > best[0]:
                best = (price, description)
    if best is None:
        return []
    return [best[1]]


def _list_row(receipt: dict[str, Any], *, just_added: bool) -> dict[str, Any]:
    raw_date = str(receipt.get("date") or "").strip()
    total = _receipt_total(receipt)
    return {
        "merchant": merchant_name(receipt),
        "date": raw_date,
        "date_label": short_date(raw_date) if raw_date else "",
        "total": total,
        "total_label": format_money(total),
        "just_added": just_added,
    }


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


def _source_line(
    used: list[dict[str, Any]],
    catalog: list[dict[str, Any]],
    single: bool,
    lang: str = "en",
) -> str:
    """Short card footer — one receipt, or the whole Your receipts count."""
    from app.domain.copy import page_copy

    copy = page_copy(lang)
    if single or len(catalog) <= 1:
        receipt = used[0] if used else (catalog[0] if catalog else {})
        label = merchant_name(receipt)
        raw_date = str(receipt.get("date") or "").strip()
        if raw_date:
            return copy["from_receipt"].format(merchant=label, when=short_date(raw_date, lang))
        return copy["from_merchant"].format(merchant=label)
    return copy["across_receipts"].format(count=len(catalog))


def _month_phrase(month_name: str | None, lang: str) -> str:
    if not month_name:
        return ""
    if lang == "de":
        return f" im {month_name}"
    return f" in {month_name}"


def _per_category_answer(
    receipts: list[dict[str, Any]], month_name: str | None, lang: str = "en"
) -> str:
    from app.domain.copy import category_label

    totals: dict[str, float] = {}
    for receipt in receipts:
        for name, amount in category_totals(receipt).items():
            totals[name] = round(totals.get(name, 0.0) + amount, 2)
    when = _month_phrase(month_name, lang)
    if not totals:
        if lang == "de":
            return f"Keine kategorisierten Ausgaben{when} auf diesen Belegen."
        return f"No categorized spending{when} on these receipts."
    order = [name for name in ("food", "drinks", "household", "snacks") if name in totals]
    extras = [name for name in sorted(totals) if name not in order]
    if lang == "de":
        parts = [
            f"{format_money(totals[name])} für {category_label(name, lang)}"
            for name in [*order, *extras]
        ]
        spent = _join_parts(parts, lang)
        return f"Sie haben {spent}{when} ausgegeben."
    parts = [f"{format_money(totals[name])} on {name}" for name in [*order, *extras]]
    spent = _join_parts(parts)
    return f"You spent {spent}{when}."


def _category_answer(
    category: str,
    receipts: list[dict[str, Any]],
    month_name: str | None,
    single: bool,
    lang: str = "en",
) -> str:
    from app.domain.copy import category_label, page_copy

    items: list[str] = []
    total = 0.0
    merchants: list[str] = []
    for receipt in receipts:
        lines = [
            item
            for item in _lines(receipt)
            if str(item.get("category") or "").strip().lower() == category
        ]
        if not lines:
            continue
        amount = round(sum(float(item.get("price") or 0) for item in lines), 2)
        total = round(total + amount, 2)
        merchants.append(merchant_name(receipt))
        fallback = page_copy(lang)["item_one"]
        items.extend(str(item.get("description") or "").strip() or fallback for item in lines)
    when = _month_phrase(month_name, lang)
    label = category_label(category, lang)
    if total <= 0:
        if lang == "de":
            if single:
                return f"Keine {label} auf diesem Beleg{when}."
            return f"Keine {label}{when} über Ihre Belege."
        if single:
            return f"No {category} on this receipt{when}."
        return f"No {category}{when} across your receipts."
    money = format_money(total)
    if lang == "de":
        if single:
            return (
                f"Sie haben {money} für {label} auf diesem Beleg{when} ausgegeben "
                f"({_item_phrase(items, lang)})."
            )
        named = f" ({_join_names(merchants, lang)})" if merchants else ""
        return f"Sie haben {money} für {label}{when} ausgegeben{named}."
    if single:
        return f"You spent {money} on {category} on this receipt{when} ({_item_phrase(items)})."
    named = f" ({_join_names(merchants)})" if merchants else ""
    return f"You spent {money} on {category}{when}{named}."


def _total_answer(
    receipts: list[dict[str, Any]],
    month_name: str | None,
    single: bool,
    lang: str = "en",
) -> str:
    total = 0.0
    for receipt in receipts:
        total = round(total + _receipt_total(receipt), 2)
    money = format_money(total)
    when = _month_phrase(month_name, lang)
    if lang == "de":
        if single:
            return f"Sie haben {money} auf diesem Beleg{when} ausgegeben."
        return f"Sie haben {money}{when} ausgegeben."
    if single:
        return f"You spent {money} on this receipt{when}."
    return f"You spent {money}{when}."


def _receipt_total(receipt: dict[str, Any]) -> float:
    if receipt.get("total") is not None:
        return float(receipt["total"])
    return round(sum(float(item.get("price") or 0) for item in _lines(receipt)), 2)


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


def _ranked_item_answer(
    records: list[dict[str, Any]],
    *,
    rank: str,
    month_name: str | None,
    single: bool,
    category: str | None,
    lang: str = "en",
) -> str:
    from app.domain.copy import category_label

    when = _month_phrase(month_name, lang)
    if not records:
        if lang == "de":
            where = "auf diesem Beleg" if single else "auf diesen Belegen"
            what = f"{category_label(category, lang)}-Positionen" if category else "Positionen"
            return f"Keine {what}{when} {where}."
        where = "on this receipt" if single else "on these receipts"
        what = f"{category} items" if category else "line items"
        return f"No {what}{when} {where}."
    target = max(record["price"] for record in records)
    if rank == "least":
        target = min(record["price"] for record in records)
    winners: list[dict[str, Any]] = []
    seen: set[str] = set()
    for record in records:
        if record["price"] != target:
            continue
        key = record["description"].casefold()
        if key in seen:
            continue
        seen.add(key)
        winners.append(record)
    if lang == "de":
        label = "teuerste" if rank == "most" else "günstigste"
        if len(winners) == 1:
            winner = winners[0]
            return (
                f"Die {label} Position war {winner['description']}, "
                f"{format_money(winner['price'])}."
            )
        parts = [f"{winner['description']}, {format_money(winner['price'])}" for winner in winners]
        return f"Die {label}n Positionen waren {_join_parts(parts, lang)}."
    label = "most expensive" if rank == "most" else "least expensive"
    if len(winners) == 1:
        winner = winners[0]
        return f"The {label} item was {winner['description']}, {format_money(winner['price'])}."
    parts = [f"{winner['description']}, {format_money(winner['price'])}" for winner in winners]
    return f"The {label} items were {_join_parts(parts)}."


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


def _named_item_answer(matches: list[dict[str, Any]], lang: str = "en") -> str:
    name = str(matches[0]["description"])
    prices = {match["price"] for match in matches}
    merchants: list[str] = []
    seen_merchants: set[str] = set()
    for match in matches:
        merchant = str(match["merchant"])
        if merchant in seen_merchants:
            continue
        seen_merchants.add(merchant)
        merchants.append(merchant)
    if len(prices) == 1:
        money = format_money(matches[0]["price"])
        if lang == "de":
            if len(merchants) == 1:
                return f"{name} hat {money} gekostet."
            return f"{name} hat {money} gekostet ({_join_names(merchants, lang)})."
        if len(merchants) == 1:
            return f"{name} cost {money}."
        return f"{name} cost {money} ({_join_names(merchants)})."
    parts: list[str] = []
    seen_prices: set[tuple[str, float]] = set()
    for match in matches:
        key = (str(match["merchant"]), float(match["price"]))
        if key in seen_prices:
            continue
        seen_prices.add(key)
        if lang == "de":
            parts.append(f"{format_money(match['price'])} bei {match['merchant']}")
        else:
            parts.append(f"{format_money(match['price'])} at {match['merchant']}")
    if lang == "de":
        return f"{name} hat {_join_parts(parts, lang)} gekostet."
    return f"{name} cost {_join_parts(parts)}."


def _named_item_source(
    matches: list[dict[str, Any]],
    used: list[dict[str, Any]],
    catalog: list[dict[str, Any]],
    single: bool,
    lang: str = "en",
) -> str:
    merchants = {match["merchant"] for match in matches}
    if single or len(merchants) == 1:
        return _source_line([matches[0]["receipt"]], catalog, True, lang)
    return _source_line(used, catalog, False, lang)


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


def _lines(receipt: dict[str, Any]) -> list[dict[str, Any]]:
    items = receipt.get("line_items") or []
    return [item for item in items if isinstance(item, dict)]


def _item_phrase(items: list[str], lang: str = "en") -> str:
    names = [name for name in items if name]
    if not names:
        return "keine Positionen" if lang == "de" else "no line items"
    if lang == "de":
        if len(names) == 1:
            return f"1 Position: {names[0]}"
        return f"{len(names)} Positionen: {_join_names(names, lang)}"
    if len(names) == 1:
        return f"1 item: {names[0]}"
    return f"{len(names)} items: {_join_names(names)}"


def _join_names(names: list[str], lang: str = "en") -> str:
    joiner = "und" if lang == "de" else "and"
    if len(names) <= 1:
        return names[0] if names else ""
    if len(names) == 2:
        return f"{names[0]} {joiner} {names[1]}"
    if lang == "de":
        return f"{', '.join(names[:-1])} und {names[-1]}"
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def _join_parts(parts: list[str], lang: str = "en") -> str:
    return _join_names(parts, lang)


def _parse_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
