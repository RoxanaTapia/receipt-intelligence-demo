"""CSV and Excel downloads of this browser's receipts.

Story: the visitor downloads the same lines shown under Your receipts.
Steps:
    1. Collect this session's line rows.
    2. Return a CSV or Excel attachment.
"""

from __future__ import annotations

from export.receipts import render_csv, render_xlsx
from fastapi import APIRouter, Request
from fastapi.responses import Response

from routes.download import attachment
from routes.receipts import session_rows

router = APIRouter()


@router.get("/export/receipts.csv")
def export_receipts_csv(request: Request) -> Response:
    """Download this browser's receipts as UTF-8 CSV."""
    # Step 1: this session's rows. Step 2: CSV attachment.
    return attachment(
        render_csv(session_rows(request)),
        media_type="text/csv; charset=utf-8",
        filename="receipts.csv",
    )


@router.get("/export/receipts.xlsx")
def export_receipts_xlsx(request: Request) -> Response:
    """Download this browser's receipts as an Excel workbook."""
    # Step 1: this session's rows. Step 2: Excel attachment.
    return attachment(
        render_xlsx(session_rows(request)),
        media_type=("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        filename="receipts.xlsx",
    )
