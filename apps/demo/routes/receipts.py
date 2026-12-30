"""Receipts on disk for this browser.

Story: the page, the question form, and the spreadsheet read the same files.
Steps:
    1. Read one JSON file from the shared volume.
    2. Find a saved sample, the visible catalog, or this session's rows.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import settings
from domain.examples import get_example, session_catalog
from domain.receipt_answers import catalog_payloads
from domain.sample_receipt import MERCHANT as SAMPLE_MERCHANT
from export.receipts import LineRow, line_rows
from fastapi import Request
from panels.live import _resolve_live_panel
from services.session import owned_filenames


def load_persisted_receipt(filename: str) -> dict[str, Any] | None:
    """Read categorized JSON from the shared receipts volume."""
    path = settings.RECEIPT_DATA_PATH / Path(filename).name
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def saved_sample(request: Request) -> tuple[dict[str, Any], str] | None:
    """Sample already stored for this browser, when the file is still on disk.

    A second tap can show that copy. The ingest workflow does not run again.
    """
    newest: tuple[float, str, dict[str, Any]] | None = None
    for name in owned_filenames(request):
        path = settings.RECEIPT_DATA_PATH / name
        try:
            receipt = load_persisted_receipt(name)
            mtime = path.stat().st_mtime
        except (OSError, json.JSONDecodeError):
            continue
        if receipt is None:
            continue
        merchant = str(receipt.get("merchant") or "").strip()
        if merchant != SAMPLE_MERCHANT:
            continue
        if newest is None or mtime >= newest[0]:
            newest = (mtime, name, receipt)
    if newest is None:
        return None
    return newest[2], newest[1]


def visible_receipts(request: Request) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Catalog shown under Your receipts, plus the receipt on the review card."""
    examples, live_imports = session_catalog(
        settings.SEED_DIR, settings.RECEIPT_DATA_PATH, owned_filenames(request)
    )
    selected = get_example(examples, None, live_imports=live_imports)
    current, _ = _resolve_live_panel(None, selected, live_imports)
    return catalog_payloads(examples, live_imports), current


def session_rows(request: Request) -> list[LineRow]:
    """Receipts under Your receipts for this cookie, not the shared API."""
    examples, live_imports = session_catalog(
        settings.SEED_DIR, settings.RECEIPT_DATA_PATH, owned_filenames(request)
    )
    return line_rows(examples, live_imports)


def filename_from_live_id(example_id: str) -> str | None:
    """Map ``live-<stem>`` to the JSON basename on the shared volume."""
    if not example_id.startswith("live-"):
        return None
    stem = example_id.removeprefix("live-")
    if not stem or "/" in stem or "\\" in stem or stem in {".", ".."}:
        return None
    return f"{stem}.json"
