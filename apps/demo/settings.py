"""Paths, env knobs, and the browser-facing URL prefix.

Story: the page needs one place for folders, the demo window, and ROOT_PATH.
Steps:
    1. Locate the app, kit, seed, samples, and receipts folders.
    2. Read the demo window and the public URL prefix.
    3. Load the inlined panel CSS.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent


def _demo_kit_dir(app_dir: Path | None = None) -> Path:
    """Locate the vendored kit without editing the hashed files.

    A local checkout keeps it at the repo root. The image copies that
    same folder next to the app files.
    """
    override = os.getenv("DEMO_KIT_DIR")
    if override:
        return Path(override)
    root = APP_DIR if app_dir is None else app_dir
    beside_app = root / "vendor" / "demo-kit"
    if (beside_app / "VERSION").is_file():
        return beside_app
    for parent in root.parents:
        candidate = parent / "vendor" / "demo-kit"
        if (candidate / "VERSION").is_file():
            return candidate
    raise FileNotFoundError(f"Vendored demo kit not found next to {root} or in a parent folder.")


DEMO_KIT_DIR = _demo_kit_dir()
SEED_DIR = Path(os.getenv("SEED_DIR", str(APP_DIR / "seed")))
SAMPLES_DIR = Path(os.getenv("SAMPLES_DIR", str(APP_DIR / "samples")))
RECEIPT_DATA_PATH = Path(os.getenv("RECEIPT_DATA_PATH", "/data/receipts"))
API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
N8N_INGEST_WEBHOOK_URL = os.getenv(
    "N8N_INGEST_WEBHOOK_URL",
    "http://n8n:5678/webhook/receipt-demo-ingest",
)
# Explicit seed + live-sample window. Analytics is corpus-wide; dates keep the demo stable.
DEMO_START_DATE = os.getenv("DEMO_START_DATE", "2026-07-01")
DEMO_END_DATE = os.getenv("DEMO_END_DATE", "2026-08-31")
# Public URL prefix as seen by the browser (e.g. "/app" behind Caddy handle_path).
# The proxy strips /app before the request arrives. Do not pass this into
# FastAPI: with root_path set, Starlette's Mount looks up the full path
# inside the static directory and 404s every file under /demo-kit and /static.
# public_url() adds the prefix back on links, redirects, and form actions.
# Keep empty for local host publish on :8080. Shared-edge / solo Caddy set /app.
ROOT_PATH = os.getenv("ROOT_PATH", "").rstrip("/")
# Inlined so the demo stays styled even if /app/static/* is mis-proxied.
_CSS_FILES = ("shared", "examples", "spending", "ask", "live", "case")


def _load_demo_css() -> str:
    folder = APP_DIR / "static" / "panels"
    return "\n\n".join((folder / f"{name}.css").read_text(encoding="utf-8") for name in _CSS_FILES)


DEMO_CSS = _load_demo_css()


def public_url(path: str = "/") -> str:
    """Browser-facing URL under ROOT_PATH, or path-relative when ROOT_PATH is empty."""
    norm = path if path.startswith("/") else f"/{path}"
    if ROOT_PATH:
        return f"{ROOT_PATH}{norm}"
    # Relative to the current directory URL (works when the page is /app/).
    if norm == "/":
        return "./"
    return norm.lstrip("/")
