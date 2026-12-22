"""Visitor demo entrypoint.

Story: one FastAPI app serves the visitor page, sample download, ingest,
questions, and spreadsheet exports.
Steps:
    1. Mount static files and the vendored kit.
    2. Register each route group.
"""

from __future__ import annotations

import mimetypes

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routes.ask import router as ask_router
from app.routes.export import router as export_router
from app.routes.home import router as home_router
from app.routes.ingest import router as ingest_router
from app.routes.live_import import router as live_import_router
from app.settings import APP_DIR, DEMO_KIT_DIR

# Browsers accept these from the kit's @font-face rules.
mimetypes.add_type("font/woff2", ".woff2", strict=True)

app = FastAPI(title="Receipt Intelligence Demo")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.mount("/demo-kit", StaticFiles(directory=DEMO_KIT_DIR), name="demo-kit")

# Step 2: register each route group.
app.include_router(home_router)
app.include_router(export_router)
app.include_router(ingest_router)
app.include_router(ask_router)
app.include_router(live_import_router)
