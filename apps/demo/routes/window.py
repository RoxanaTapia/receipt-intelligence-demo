"""Normalize the visitor date window.

Story: every form posts start and end dates that must stay inside a real span.
"""

from __future__ import annotations

from datetime import date

import settings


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
