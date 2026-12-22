"""Live companion clients used by the visitor routes.

Story: the page talks to the analytics API and the ingest webhook.
Steps:
    1. Build one API client from the configured base URL.
    2. Build one ingest client from the webhook URL.
"""

from __future__ import annotations

from app import settings
from app.services.api import ReceiptApiClient
from app.services.ingest import N8nIngestClient

api = ReceiptApiClient(settings.API_BASE_URL)
n8n = N8nIngestClient(settings.N8N_INGEST_WEBHOOK_URL)
