"""Sample ingest: operator upload and the visitor one-click read.

Story: the visitor reads the allowlisted sample; an operator may upload that same file.
Steps:
    1. Keep the posted window, question, and stepper.
    2. Reuse a saved sample, or refuse when the allowance is full.
    3. Trigger ingest and render the page with the persisted receipt.
"""

from __future__ import annotations

import time

from domain.copy import page_copy, resolve_lang
from domain.sample import SAMPLE_ID, validate_demo_sample
from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from panels.page import parse_posted_step, render_page
from services import clients
from services.ingest import N8nIngestError
from services.usage import allow_sample_read

from routes.operator import operator_session
from routes.receipts import load_persisted_receipt, saved_sample
from routes.summary import safe_summary
from routes.window import parse_window

router = APIRouter()


def extract_sample_page(
    request: Request,
    *,
    example: str | None,
    window_start: str,
    window_end: str,
    question: str = "",
    preserve_step: int | None = None,
) -> HTMLResponse:
    """Trigger allowlisted ingest and render the visitor page.

    Story: snapshot spending, ask ingest to read the sample, then show the receipt.
    Steps:
        1. Snapshot the spending summary before ingest writes.
        2. Trigger the allowlisted sample read.
        3. Load the persisted JSON, or show why it is not on the volume yet.
    """
    # Step 1: snapshot spending before ingest writes so the UI can show before → after bars.
    summary_before, _ = safe_summary(window_start, window_end)
    started = time.monotonic()
    place = {"question": question, "preserve_step": preserve_step}

    try:
        # Step 2: trigger the allowlisted sample read.
        meta = clients.n8n.trigger_sample(SAMPLE_ID)
    except N8nIngestError as exc:
        return render_page(
            request,
            example=example,
            live_error=(
                f"{exc}. Import alone is not enough: the ingest workflow must be "
                "Active/Published in n8n (see DEPLOYMENT.md § Live sample PDF)."
            ),
            summary_before=summary_before,
            window_start=window_start,
            window_end=window_end,
            ingest_elapsed=time.monotonic() - started,
            **place,
        )

    filename = str(meta["persistedFilename"])
    # Step 3: load the persisted JSON, or say it is not on the volume yet.
    receipt = load_persisted_receipt(filename)
    elapsed = time.monotonic() - started
    if receipt is None:
        return render_page(
            request,
            example=example,
            live_meta=meta,
            live_error=(
                "The receipt was read, but it is not on the shared volume yet. Refresh in a moment."
            ),
            ingest_ok=True,
            summary_before=summary_before,
            window_start=window_start,
            window_end=window_end,
            ingest_elapsed=elapsed,
            **place,
        )

    # Keep the seed example in the main pane. The live panel shows this receipt.
    return render_page(
        request,
        example=example,
        live_receipt=receipt,
        live_meta=meta,
        ingest_ok=True,
        summary_before=summary_before,
        window_start=window_start,
        window_end=window_end,
        ingest_elapsed=elapsed,
        **place,
    )


@router.post("/ingest", response_class=HTMLResponse)
async def ingest(
    request: Request,
    pdf: UploadFile = File(...),
    example: str = Form(""),
    start: str = Form(""),
    end: str = Form(""),
    question: str = Form(""),
    flow_step: str = Form(""),
) -> HTMLResponse:
    """Validate uploaded sample, trigger ingest webhook, show persisted categories.

    Visitors never see this form. A request without the operator mark is refused
    so a hidden control cannot be posted back into view.
    """
    window_start, window_end = parse_window(start or None, end or None)
    kept_question = question.strip()
    kept_step = parse_posted_step(flow_step)
    if not operator_session(request):
        return render_page(
            request,
            example=example or None,
            question=kept_question,
            live_error=page_copy(resolve_lang(request))["upload_operator"],
            window_start=window_start,
            window_end=window_end,
            preserve_step=kept_step,
        )
    content = await pdf.read()
    reject = validate_demo_sample(pdf.filename, content)
    if reject:
        return render_page(
            request,
            example=example or None,
            question=kept_question,
            live_error=reject,
            window_start=window_start,
            window_end=window_end,
            preserve_step=kept_step,
        )
    return extract_sample_page(
        request,
        example=example or None,
        window_start=window_start,
        window_end=window_end,
        question=kept_question,
        preserve_step=kept_step,
    )


@router.post("/ingest-sample", response_class=HTMLResponse)
def ingest_sample(
    request: Request,
    example: str = Form(""),
    start: str = Form(""),
    end: str = Form(""),
    question: str = Form(""),
    flow_step: str = Form(""),
) -> HTMLResponse:
    """One-click extract of the vendored allowlisted sample (no upload)."""
    # Step 1: keep the posted window, question, and stepper.
    window_start, window_end = parse_window(start or None, end or None)
    kept_question = question.strip()
    kept_step = parse_posted_step(flow_step)
    # Step 2: reuse a saved sample, or refuse when the allowance is full.
    saved = saved_sample(request)
    if saved is not None:
        receipt, filename = saved
        return render_page(
            request,
            example=example or None,
            question=kept_question,
            live_receipt=receipt,
            live_meta={"ok": True, "persistedFilename": filename},
            ingest_ok=True,
            window_start=window_start,
            window_end=window_end,
            preserve_step=kept_step,
        )
    if not allow_sample_read(request):
        return render_page(
            request,
            example=example or None,
            question=kept_question,
            live_error=page_copy(resolve_lang(request))["ask_limit"],
            window_start=window_start,
            window_end=window_end,
            preserve_step=kept_step,
        )
    # Step 3: trigger ingest and render the persisted receipt.
    return extract_sample_page(
        request,
        example=example or None,
        window_start=window_start,
        window_end=window_end,
        question=kept_question,
        preserve_step=kept_step,
    )
