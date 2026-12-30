"""Hide a live import from this browser session.

Story: Remove takes the receipt off this visitor's list and leaves the shared file.
Steps:
    1. Map the posted live id to a JSON basename.
    2. Drop that name from this session's owned files.
    3. Redirect home and write the updated cookies.
"""

from __future__ import annotations

import settings
from domain.examples import load_examples
from fastapi import APIRouter, Form, Request
from panels.page import render_page
from services.session import (
    apply_session_cookies,
    forget_import,
    owned_filenames,
    session_id,
)

from routes.receipts import filename_from_live_id
from routes.redirects import home_redirect
from routes.window import parse_window

router = APIRouter()


@router.post("/live-import/delete", response_model=None)
def remove_live_import(
    request: Request,
    example: str = Form(...),
    start: str = Form(""),
    end: str = Form(""),
):
    """Hide a live import from this browser session.

    Files stay on the shared receipts volume so another visitor's extract is
    not deleted. A fresh session cookie already starts with an empty list.
    """
    window_start, window_end = parse_window(start or None, end or None)
    target = example.strip()
    # Step 1: map the posted live id to a JSON basename.
    filename = filename_from_live_id(target)
    if filename is None:
        return render_page(
            request,
            example=target,
            window_start=window_start,
            window_end=window_end,
            live_error="Could not remove that live import. It may already be gone.",
        )
    sid = session_id(request)
    # Step 2: drop that name from this session's owned files.
    owned = forget_import(owned_filenames(request), filename)
    examples = load_examples(settings.SEED_DIR, settings.RECEIPT_DATA_PATH)
    fallback = examples[0].id if examples else None
    # Step 3: redirect home and write the updated cookies.
    response = home_redirect(start=window_start, end=window_end, example=fallback)
    apply_session_cookies(response, sid, owned)
    return response
