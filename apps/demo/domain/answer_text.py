"""Answer sentences and the source line under the card."""

from __future__ import annotations

from typing import Any

from domain.catalog import _lines, _receipt_total, merchant_name, short_date
from domain.money import format_money
from domain.totals import category_totals


def _source_line(
    used: list[dict[str, Any]],
    catalog: list[dict[str, Any]],
    single: bool,
    lang: str = "en",
) -> str:
    """Short card footer — one receipt, or the whole Your receipts count."""
    from domain.copy import page_copy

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
    from domain.copy import category_label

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
    from domain.copy import category_label, page_copy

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


def _ranked_item_answer(
    records: list[dict[str, Any]],
    *,
    rank: str,
    month_name: str | None,
    single: bool,
    category: str | None,
    lang: str = "en",
) -> str:
    from domain.copy import category_label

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
