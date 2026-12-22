"""Home page, health, sample download, and GET redirects.

Story: a visitor opens the page, downloads the sample, or lands on a POST-only URL.
Steps:
    1. Serve health and the allowlisted sample PDF.
    2. Render the visitor page.
    3. Send GET hits on POST-only paths back home.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from app import settings
from app.domain.sample import SAMPLE_FILENAME, sample_pdf_path
from app.panels.page import render_page

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/sample.pdf")
def download_sample() -> FileResponse:
    """Serve the vendored allowlisted sample for visitor download."""
    path = sample_pdf_path(settings.SAMPLES_DIR)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Demo sample PDF is not packaged")
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=SAMPLE_FILENAME,
    )


@router.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    example: str | None = None,
    start: str | None = None,
    end: str | None = None,
) -> HTMLResponse:
    return render_page(request, example=example, window_start=start, window_end=end)


@router.get("/ask")
def ask_get() -> RedirectResponse:
    return RedirectResponse(url=settings.public_url("/"), status_code=303)


@router.get("/ingest")
def ingest_get() -> RedirectResponse:
    return RedirectResponse(url=settings.public_url("/"), status_code=303)


@router.get("/ingest-sample")
def ingest_sample_get() -> RedirectResponse:
    return RedirectResponse(url=settings.public_url("/"), status_code=303)


@router.get("/live-import/delete")
def remove_live_import_get() -> RedirectResponse:
    return RedirectResponse(url=settings.public_url("/"), status_code=303)
