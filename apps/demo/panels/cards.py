"""August receipt cards for the visitor page."""

from __future__ import annotations

from typing import Any

from domain.examples import ExampleReceipt
from domain.money import format_money
from domain.receipt_answers import merchant_name, story_date
from domain.sample_receipt import DATE as SAMPLE_DATE
from domain.sample_receipt import MERCHANT as SAMPLE_MERCHANT


def august_cards(
    examples: list[ExampleReceipt],
    live_imports: list[ExampleReceipt],
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Three seeded receipts, then Green Basket Market marked new.

    The new card is a label until this session reads the allowlisted sample.
    """
    seeded = [_seed_card(item, lang=lang) for item in examples]
    fresh = next(
        (item for item in live_imports if merchant_name(item.receipt) == SAMPLE_MERCHANT),
        None,
    )
    if fresh is not None:
        new_card = _seed_card(fresh, is_new=True, read=True, lang=lang)
    else:
        new_card = {
            "merchant": SAMPLE_MERCHANT,
            "when": story_date(SAMPLE_DATE, lang),
            "total_label": "",
            "is_new": True,
            "read": False,
        }
    others = [
        _seed_card(item, is_new=True, read=True, lang=lang)
        for item in live_imports
        if merchant_name(item.receipt) != SAMPLE_MERCHANT
    ]
    # The receipt you can read sits first, so a phone reaches it without a hunt.
    return [new_card, *seeded, *others]


def _seed_card(
    item: ExampleReceipt, *, is_new: bool = False, read: bool = False, lang: str = "en"
) -> dict[str, Any]:
    receipt = item.receipt
    total = receipt.get("total")
    try:
        total_label = format_money(float(total)) if total is not None else ""
    except (TypeError, ValueError):
        total_label = ""
    raw_date = str(receipt.get("date") or "")
    return {
        "merchant": merchant_name(receipt),
        "when": story_date(raw_date, lang) if raw_date else "",
        "total_label": total_label,
        "is_new": is_new,
        "read": read,
    }
