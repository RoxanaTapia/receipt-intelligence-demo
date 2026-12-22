"""Visitor copy for the English page and the German toggle.

Only the buyer-facing lines live here. The August case labels stay in the
templates, so a language switch does not rewrite the receipt flow.
"""

from __future__ import annotations

from fastapi import Request

LANG_COOKIE = "demo_lang"
SUPPORTED_LANGS = ("en", "de")

COPY: dict[str, dict[str, str]] = {
    "en": {
        "html_lang": "en",
        "page_title": "No more typing up invoices.",
        "dk_note": "Portfolio demo · fictional business · sample data",
        "hero_kicker": "Receipts and invoices",
        "hero_title": "No more typing up invoices.",
        "hero_lede": (
            "No more typing up invoices. Upload receipts and invoices and get vendor, "
            "date, line items and categories back as a clean table, with every total "
            "checked in code."
        ),
        "totals_checked": "Every total is recalculated in code, so the numbers add up.",
        "tech_heading": "Tech",
        "trust": (
            "During development I work with mock or anonymized files, keep model "
            "training turned off on my tools, and review every change myself before it ships."
        ),
        "handoff": ("You get the full setup to run on your own server, with no vendor lock-in."),
        "end_prompt": "Want this for your workflow?",
        "book_call": "Book a call",
        "lang_label": "Language",
    },
    "de": {
        "html_lang": "de",
        "page_title": "Schluss mit dem Abtippen von Rechnungen.",
        "dk_note": "Portfolio-Demo · fiktives Unternehmen · Beispieldaten",
        "hero_kicker": "Belege und Rechnungen",
        "hero_title": "Schluss mit dem Abtippen von Rechnungen.",
        "hero_lede": (
            "Schluss mit dem Abtippen von Rechnungen. Belege hochladen und Lieferant, "
            "Datum, Positionen und Kategorien als saubere Tabelle zurückbekommen, "
            "jede Summe im Code geprüft."
        ),
        "totals_checked": ("Jede Summe wird im Code nachgerechnet, damit die Zahlen stimmen."),
        "tech_heading": "Technik",
        "trust": (
            "Während der Entwicklung arbeite ich mit Beispiel- oder anonymisierten "
            "Dateien, halte Modelltraining in meinen Tools deaktiviert und prüfe jede "
            "Änderung selbst vor der Auslieferung."
        ),
        "handoff": (
            "Sie erhalten das komplette Setup für Ihren eigenen Server, ohne Anbieterbindung."
        ),
        "end_prompt": "Möchten Sie das für Ihren Ablauf?",
        "book_call": "Gespräch buchen",
        "lang_label": "Sprache",
    },
}


def resolve_lang(request: Request) -> str:
    """Pick English or German from the query, then the cookie, then English."""
    query = (request.query_params.get("lang") or "").strip().lower()
    if query in SUPPORTED_LANGS:
        return query
    cookie = (request.cookies.get(LANG_COOKIE) or "").strip().lower()
    if cookie in SUPPORTED_LANGS:
        return cookie
    return "en"


def page_copy(lang: str) -> dict[str, str]:
    """Return the copy table for a supported language."""
    return COPY[lang if lang in SUPPORTED_LANGS else "en"]
