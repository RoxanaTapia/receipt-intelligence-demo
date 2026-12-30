"""Tell an operator session from a visitor request."""

from __future__ import annotations

from fastapi import Request


def operator_session(request: Request) -> bool:
    """True when the edge marked this request as an operator session.

    The edge sends ``X-Ops-Ok`` only for that session. A value of 0, false,
    no, or off is treated as a visitor so a default header cannot flip the page.
    """
    raw = request.headers.get("x-ops-ok")
    if raw is None:
        return False
    return raw.strip().lower() not in {"0", "false", "no", "off"}
