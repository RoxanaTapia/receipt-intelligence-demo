"""Template values that every visitor page render needs."""

from __future__ import annotations

from typing import Any

import settings
from domain.copy import category_label, page_copy, resolve_lang, suggested_questions
from domain.money import DEMO_CURRENCY, format_money
from domain.receipt_answers import story_date
from domain.sample import SAMPLE_FILENAME, SAMPLE_ID, SAMPLE_VISITOR_NAME
from fastapi import Request
from routes.operator import operator_session


def base_context(request: Request) -> dict[str, Any]:
    lang = resolve_lang(request)
    return {
        "request": request,
        "root_path": settings.ROOT_PATH,
        "public_url": settings.public_url,
        "operator": operator_session(request),
        "lang": lang,
        "copy": page_copy(lang),
        "demo_css": settings.DEMO_CSS,
        "demo_start": settings.DEMO_START_DATE,
        "demo_end": settings.DEMO_END_DATE,
        "demo_currency": DEMO_CURRENCY,
        "money": format_money,
        "story_date": lambda value: story_date(value, lang),
        "category_label": lambda name: category_label(str(name or ""), lang),
        "sample_id": SAMPLE_ID,
        "sample_filename": SAMPLE_FILENAME,
        "sample_visitor_name": SAMPLE_VISITOR_NAME,
        "suggested_questions": suggested_questions(lang),
    }
