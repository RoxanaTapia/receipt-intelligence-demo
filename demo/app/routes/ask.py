"""Spending questions against the receipts on the page.

Story: answer from the visible receipts first; call the companion API only when
the page has no receipts.
Steps:
    1. Keep the posted window and the typed question.
    2. Answer from the visible catalog when it matches.
    3. Otherwise refuse, or send the question on when the page is empty.
"""

from __future__ import annotations

import time

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

from app.domain.money import present_answer_text
from app.domain.questions import prepare_question
from app.domain.receipt_answers import case_view
from app.panels.page import render_page
from app.routes.helpers import parse_window, visible_receipts
from app.services import clients
from app.services.api import ApiError
from app.services.usage import LIMIT_MESSAGE, allow_model_question

router = APIRouter()


@router.post("/ask", response_class=HTMLResponse)
def ask(
    request: Request,
    question: str = Form(...),
    example: str = Form(""),
    start: str = Form(""),
    end: str = Form(""),
) -> HTMLResponse:
    # Step 1: keep the posted window and the typed question.
    window_start, window_end = parse_window(start or None, end or None)
    cleaned = question.strip()
    answer = None
    qa_error = None
    answer_source = None
    view = None
    started = time.monotonic()

    if not cleaned:
        qa_error = "Enter a budget question first."
    else:
        receipts, current = visible_receipts(request)
        # Step 2: answer from the visible catalog when it matches.
        view = case_view(cleaned, receipts, current=current)
        if view:
            answer_source = view.source
            answer = {"answer": view.text}
        elif receipts:
            # Skip the API so a volume-wide total cannot contradict the cards.
            qa_error = (
                "I couldn't match that to a spending question for these receipts. "
                "Try a suggested question, or a category (food, drinks, snacks…)."
            )
        else:
            # Step 3: the only call to the API /questions endpoint (two model calls).
            if allow_model_question(request):
                try:
                    routed_question = prepare_question(
                        cleaned,
                        window_start=window_start,
                        window_end=window_end,
                    )
                    raw = clients.api.ask(
                        routed_question,
                        start_date=window_start,
                        end_date=window_end,
                    )
                    text = present_answer_text(str(raw.get("answer") or ""))
                    answer = {**raw, "answer": text} if text else raw
                except ApiError as exc:
                    qa_error = str(exc)
            else:
                qa_error = LIMIT_MESSAGE

    elapsed = time.monotonic() - started
    # An empty question is a validation note, not an answer we timed.
    ask_elapsed = elapsed if answer or (qa_error and cleaned) else None
    return render_page(
        request,
        example=example or None,
        question=cleaned,
        answer=answer,
        answer_source=answer_source,
        case_answer=view,
        ask_elapsed=ask_elapsed,
        qa_error=qa_error,
        window_start=window_start,
        window_end=window_end,
    )
