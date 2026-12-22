"""Shared route helpers: window, receipts on disk, and redirects.

Story: every visitor form needs the same date window, catalog, and home redirect.
Steps:
    1. Normalize the posted dates.
    2. Read this browser's receipts from the shared volume.
    3. Send the visitor back to the page with the same window.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from fastapi import Request
from fastapi.responses import RedirectResponse, Response

from app import settings
from app.domain.examples import get_example, session_catalog
from app.domain.receipt_answers import catalog_payloads
from app.domain.sample_receipt import MERCHANT as SAMPLE_MERCHANT
from app.export.receipts import LineRow, line_rows
from app.panels.live import _resolve_live_panel
from app.services import clients
from app.services.api import ApiError
from app.services.session import owned_filenames


def operator_session(request: Request) -> bool:
    """True when the edge marked this request as an operator session.

    The edge sends ``X-Ops-Ok`` only for that session. A value of 0, false,
    no, or off is treated as a visitor so a default header cannot flip the page.
    """
    raw = request.headers.get("x-ops-ok")
    if raw is None:
        return False
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def parse_window(start: str | None, end: str | None) -> tuple[str, str]:
    """Normalize visitor date filters; fall back to the default demo window."""
    start_s = (start or settings.DEMO_START_DATE).strip()
    end_s = (end or settings.DEMO_END_DATE).strip()
    try:
        start_d = date.fromisoformat(start_s)
        end_d = date.fromisoformat(end_s)
    except ValueError:
        return settings.DEMO_START_DATE, settings.DEMO_END_DATE
    if start_d > end_d:
        start_d, end_d = end_d, start_d
    return start_d.isoformat(), end_d.isoformat()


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


def safe_summary(start: str, end: str) -> tuple[dict[str, Any] | None, str | None]:
    """Fetch window summary; return (summary, error)."""
    try:
        clients.api.health()
        return clients.api.summary(start, end), None
    except ApiError as exc:
        return None, str(exc)


def home_redirect(
    *,
    start: str,
    end: str,
    example: str | None = None,
) -> RedirectResponse:
    """303 back to the demo page with window (and optional example) query params."""
    params: dict[str, str] = {"start": start, "end": end}
    if example:
        params["example"] = example
    base = settings.public_url("/")
    sep = "&" if "?" in base else "?"
    return RedirectResponse(url=f"{base}{sep}{urlencode(params)}", status_code=303)


def session_rows(request: Request) -> list[LineRow]:
    """Receipts under Your receipts for this cookie, not the shared API."""
    examples, live_imports = session_catalog(
        settings.SEED_DIR, settings.RECEIPT_DATA_PATH, owned_filenames(request)
    )
    return line_rows(examples, live_imports)


def attachment(content: bytes, *, media_type: str, filename: str) -> Response:
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def filename_from_live_id(example_id: str) -> str | None:
    """Map ``live-<stem>`` to the JSON basename on the shared volume."""
    if not example_id.startswith("live-"):
        return None
    stem = example_id.removeprefix("live-")
    if not stem or "/" in stem or "\\" in stem or stem in {".", ".."}:
        return None
    return f"{stem}.json"
