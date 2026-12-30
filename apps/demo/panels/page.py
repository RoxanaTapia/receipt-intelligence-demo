"""Assemble the visitor page from examples, the live panel, and spending contrast.

Story: one HTML page shows the sample, the live receipt, spending, and the answer.
Steps:
    1. Read this browser's catalog and the spending summary.
    2. Pick the live panel and the stepper.
    3. Render the template and write the session cookies.
"""

from __future__ import annotations

from typing import Any

import settings
from domain.catalog import receipt_list_rows
from domain.copy import LANG_COOKIE, display_question, resolve_lang
from domain.examples import get_example, session_catalog
from domain.receipt_answers import CaseView
from domain.sample import sample_pdf_path
from domain.spending import _spending_contrast
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from routes.summary import safe_summary
from routes.window import parse_window
from session.cookies import (
    apply_session_cookies,
    owned_filenames,
    remember_import,
    session_id,
)

from panels.cards import august_cards
from panels.context import base_context
from panels.live import (
    _resolve_live_panel,
    format_answer_time,
    format_read_summary,
    line_item_count,
)
from panels.stepper import choose_flow_step, parse_posted_step

templates = Jinja2Templates(directory=str(settings.APP_DIR / "templates"))

# Keep the posted-step helper on this module so existing tests still import it here.
__all__ = ["parse_posted_step", "render_page"]


def render_page(
    request: Request,
    *,
    example: str | None = None,
    question: str = "",
    answer: dict[str, Any] | None = None,
    answer_source: str | None = None,
    qa_error: str | None = None,
    live_receipt: dict[str, Any] | None = None,
    live_meta: dict[str, Any] | None = None,
    live_error: str | None = None,
    ingest_ok: bool = False,
    ingest_elapsed: float | None = None,
    ask_elapsed: float | None = None,
    case_answer: CaseView | None = None,
    summary_before: dict[str, Any] | None = None,
    window_start: str | None = None,
    window_end: str | None = None,
    preserve_step: int | None = None,
) -> HTMLResponse:
    """Render the visitor page for this request.

    Story: gather the catalog, the live receipt, and spending, then paint the page.
    Steps:
        1. Normalize the window and remember a new live import.
        2. Load the catalog, summary, live panel, and spending contrast.
        3. Choose the stepper and scroll target.
        4. Render the template and write cookies.
    """
    # Step 1: normalize the window and remember a new live import.
    lang = resolve_lang(request)
    start, end = parse_window(window_start, window_end)
    sid = session_id(request)
    owned = owned_filenames(request)
    if live_meta:
        owned = remember_import(owned, str(live_meta.get("persistedFilename") or ""))

    # Step 2: load the catalog, summary, live panel, and spending contrast.
    examples, live_imports = session_catalog(settings.SEED_DIR, settings.RECEIPT_DATA_PATH, owned)
    selected = get_example(examples, example, live_imports=live_imports)
    summary, api_error = safe_summary(start, end)
    api_ok = summary is not None and api_error is None
    panel_receipt, panel_example = _resolve_live_panel(live_receipt, selected, live_imports)
    contrast = _spending_contrast(
        summary=summary,
        summary_before=summary_before,
        start=start,
        end=end,
        panel_receipt=panel_receipt,
        seed_dir=settings.SEED_DIR,
    )
    # Step 3: choose the stepper and scroll target.
    flow_step, scroll_target = choose_flow_step(
        answer=answer,
        qa_error=qa_error,
        ingest_ok=ingest_ok,
        panel_receipt=panel_receipt,
        preserve_step=preserve_step,
    )

    source = answer_source or ""
    elapsed = ingest_elapsed
    if elapsed is None:
        raw = request.cookies.get("demo_read_s")
        try:
            elapsed = float(raw) if raw is not None else None
        except ValueError:
            elapsed = None
    read_summary = ""
    if panel_receipt:
        read_summary = format_read_summary(line_item_count(panel_receipt), elapsed, lang)

    # Step 4: render the template and write cookies.
    response = templates.TemplateResponse(
        request,
        "index.html",
        {
            **base_context(request),
            "examples": examples,
            "live_imports": live_imports,
            "august_cards": august_cards(examples, live_imports, lang),
            "your_receipts": receipt_list_rows(examples, live_imports),
            "selected": selected,
            "picked_example": bool(example),
            "summary": summary,
            "summary_before": summary_before,
            **contrast,
            "window_start": start,
            "window_end": end,
            "api_ok": api_ok,
            "api_error": api_error,
            "answer": answer,
            "answer_source": source if answer and answer.get("answer") else "",
            "answer_time": format_answer_time(ask_elapsed, lang) if answer else "",
            "ask_elapsed": ask_elapsed,
            "case_answer": case_answer if answer else None,
            "cited_lines": list(case_answer.cited) if case_answer and answer else [],
            "question": question,
            "display_question": display_question(question, lang),
            "qa_error": qa_error,
            "live_receipt": live_receipt,
            "live_panel": panel_receipt,
            "live_panel_example": panel_example,
            "live_meta": live_meta,
            "live_error": live_error,
            "ingest_ok": ingest_ok,
            "read_summary": read_summary,
            "read_count": line_item_count(panel_receipt) if panel_receipt else 0,
            "read_seconds": elapsed,
            "sample_ready": sample_pdf_path(settings.SAMPLES_DIR).is_file(),
            "scroll_target": scroll_target,
            "flow_step": flow_step,
        },
    )
    apply_session_cookies(response, sid, owned)
    response.set_cookie(
        LANG_COOKIE,
        resolve_lang(request),
        max_age=60 * 60 * 24 * 365,
        samesite="lax",
        path="/",
    )
    if ingest_elapsed is not None:
        response.set_cookie(
            "demo_read_s",
            f"{ingest_elapsed:.3f}",
            max_age=60 * 60 * 12,
            httponly=True,
            samesite="lax",
            path="/",
        )
    return response
