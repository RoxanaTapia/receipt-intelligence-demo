"""Fetch the spending summary for the posted window."""

from __future__ import annotations

from typing import Any

from services import clients
from services.api import ApiError


def safe_summary(start: str, end: str) -> tuple[dict[str, Any] | None, str | None]:
    """Fetch window summary; return (summary, error)."""
    try:
        clients.api.health()
        return clients.api.summary(start, end), None
    except ApiError as exc:
        return None, str(exc)
