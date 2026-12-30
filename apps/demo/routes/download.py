"""Build a file download with the visitor filename."""

from __future__ import annotations

from fastapi.responses import Response


def attachment(content: bytes, *, media_type: str, filename: str) -> Response:
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
