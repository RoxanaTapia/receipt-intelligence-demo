"""Catalog rows and receipt labels for the visitor list.

Story: the Your receipts list and the answer card read the same receipt fields.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from domain.money import format_money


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


def _receipt_total(receipt: dict[str, Any]) -> float:
    if receipt.get("total") is not None:
        return float(receipt["total"])
    return round(sum(float(item.get("price") or 0) for item in _lines(receipt)), 2)


def _lines(receipt: dict[str, Any]) -> list[dict[str, Any]]:
    items = receipt.get("line_items") or []
    return [item for item in items if isinstance(item, dict)]


def _parse_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
