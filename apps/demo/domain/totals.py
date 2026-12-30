"""Category totals from the receipts on the page."""

from __future__ import annotations

from typing import Any

from domain.catalog import _lines

CATEGORIES = ("snacks", "household", "drinks", "food")
_CATEGORY_ORDER = ("food", "drinks", "household", "snacks")


def category_totals(receipt: dict[str, Any]) -> dict[str, float]:
    """Sum line prices per category on one receipt."""
    totals: dict[str, float] = {}
    for item in _lines(receipt):
        name = str(item.get("category") or "").strip().lower()
        if not name:
            continue
        totals[name] = round(totals.get(name, 0.0) + float(item.get("price") or 0), 2)
    return totals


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
