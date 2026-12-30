"""Send the visitor back to the page with the same window."""

from __future__ import annotations

from urllib.parse import urlencode

import settings
from fastapi.responses import RedirectResponse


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
