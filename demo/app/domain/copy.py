"""Visitor copy for the English page and the German toggle.

Buyer-facing lines and the remaining /app/ chrome live here, so a language
switch rewrites labels without changing totals or export.
"""

from __future__ import annotations

from fastapi import Request

from app.domain.questions import SUGGESTED_QUESTIONS

LANG_COOKIE = "demo_lang"
SUPPORTED_LANGS = ("en", "de")

CATEGORY_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "food": "food",
        "drinks": "drinks",
        "household": "household",
        "snacks": "snacks",
    },
    "de": {
        "food": "Lebensmittel",
        "drinks": "Getränke",
        "household": "Haushalt",
        "snacks": "Snacks",
    },
}

COPY: dict[str, dict[str, str]] = {
    "en": {
        "html_lang": "en",
        "page_title": "No more typing up invoices.",
        "skip": "Skip to content",
        "back_portfolio": "Back to portfolio",
        "log_out": "Log out",
        "theme_auto": "Auto",
        "theme_auto_hint": "Same as this device",
        "theme_light": "Light",
        "theme_dark": "Dark",
        "dk_note": "Portfolio demo · fictional business · sample data",
        "hero_kicker": "Receipts and invoices",
        "hero_title": "No more typing up invoices.",
        "hero_lede": (
            "Upload receipts and invoices and get vendor, date, line items and "
            "categories back as a clean table, with every total checked in code."
        ),
        "case_note": (
            "Where did August go? Corner Studio is a fictional studio. "
            "Every figure is sample data, in demo currency (DC)."
        ),
        "flow_label": "Case steps",
        "step_receipts": "August receipts",
        "step_read": "Read",
        "step_ask": "Ask",
        "no_receipts": "No receipts loaded yet. Seed the shared volume with",
        "no_receipts_then": ", then refresh.",
        "receipts_heading": "August receipts",
        "receipts_meta": "Four sample receipts. The new one is still a label until you read it.",
        "status_new": "New",
        "status_added": "Just added",
        "sample_data": "Sample data",
        "card_wait": "Sample data. No figure until it is read.",
        "read_receipt": "Read this receipt",
        "reading_receipt": "Reading this receipt…",
        "sample_missing": "Sample PDF is missing from the container",
        "upload_or": "Or upload",
        "download_sample": "Download the sample",
        "download_named": "Download",
        "upload_same": "Upload that same file",
        "extract_receipt": "Extract receipt",
        "review_heading": "Read this receipt",
        "table_item": "Item",
        "table_category": "Category",
        "table_total": "Total",
        "ask_heading": "Ask about August",
        "ask_hint": "Tap a question.",
        "ask_button": "Ask",
        "thinking": "Thinking…",
        "suggested_label": "Suggested questions",
        "chip_snacks": "Snacks in August",
        "chip_category": "Spend per category",
        "chip_expensive": "Most expensive item",
        "end_heading": "Take this with you",
        "end_meta": "The figures above are sample data. Download them.",
        "download_sheet": "Download as spreadsheet",
        "download_csv": "Download CSV",
        "totals_checked": "Every total is recalculated in code, so the numbers add up.",
        "tech_heading": "Tech",
        "hosted_ai": "Hosted AI API",
        "trust": (
            "During development I work with mock or anonymized files, keep model "
            "training turned off on my tools, and review every change myself before it ships."
        ),
        "handoff": ("You get the full setup to run on your own server, with no vendor lock-in."),
        "end_prompt": "Want this for your workflow?",
        "book_call": "Book a call",
        "lang_label": "Language",
        "find_me": "Find me on",
        "footer_role": (
            "Senior AI Engineer · AI engineering for documents · Ex-Zalando · M.Sc. TU Berlin"
        ),
        "item_one": "item",
        "item_many": "items",
        "answered_in": "Answered in",
        "ask_empty": "Enter a budget question first.",
        "ask_unmatched": (
            "I couldn't match that to a spending question for these receipts. "
            "Try a suggested question, or a category (food, drinks, snacks…)."
        ),
        "ask_limit": (
            "This demo has reached its limit for now. "
            "Please try again later, or book a short call and I'll walk you through it."
        ),
        "upload_operator": "Upload is for an operator session.",
        "across_receipts": "Across your {count} receipts",
        "from_receipt": "From {merchant}, {when}",
        "from_merchant": "From {merchant}",
    },
    "de": {
        "html_lang": "de",
        "page_title": "Schluss mit dem Abtippen von Rechnungen.",
        "skip": "Zum Inhalt",
        "back_portfolio": "Zurück zum Portfolio",
        "log_out": "Abmelden",
        "theme_auto": "Auto",
        "theme_auto_hint": "Wie dieses Gerät",
        "theme_light": "Hell",
        "theme_dark": "Dunkel",
        "dk_note": "Portfolio-Demo · fiktives Unternehmen · Beispieldaten",
        "hero_kicker": "Belege und Rechnungen",
        "hero_title": "Schluss mit dem Abtippen von Rechnungen.",
        "hero_lede": (
            "Belege und Rechnungen hochladen und Lieferant, Datum, Positionen und "
            "Kategorien als saubere Tabelle zurückbekommen, jede Summe im Code geprüft."
        ),
        "case_note": (
            "Wohin ist der August verschwunden? Corner Studio ist ein fiktives Studio. "
            "Alle Zahlen sind Beispieldaten, in Demo-Währung (DC)."
        ),
        "flow_label": "Schritte",
        "step_receipts": "August-Belege",
        "step_read": "Lesen",
        "step_ask": "Fragen",
        "no_receipts": "Noch keine Belege geladen. Das gemeinsame Volume mit",
        "no_receipts_then": " befüllen, dann neu laden.",
        "receipts_heading": "August-Belege",
        "receipts_meta": (
            "Vier Beispielbelege. Der neue bleibt eine Beschriftung, bis Sie ihn lesen."
        ),
        "status_new": "Neu",
        "status_added": "Gerade hinzugefügt",
        "sample_data": "Beispieldaten",
        "card_wait": "Beispieldaten. Noch keine Zahl, bis der Beleg gelesen ist.",
        "read_receipt": "Diesen Beleg lesen",
        "reading_receipt": "Dieser Beleg wird gelesen…",
        "sample_missing": "Die Beispiel-PDF fehlt im Container",
        "upload_or": "Oder hochladen:",
        "download_sample": "Beispiel herunterladen",
        "download_named": "Herunterladen",
        "upload_same": "Dieselbe Datei hochladen",
        "extract_receipt": "Beleg auslesen",
        "review_heading": "Diesen Beleg lesen",
        "table_item": "Position",
        "table_category": "Kategorie",
        "table_total": "Summe",
        "ask_heading": "Fragen zum August",
        "ask_hint": "Frage antippen.",
        "ask_button": "Fragen",
        "thinking": "Einen Moment…",
        "suggested_label": "Vorgeschlagene Fragen",
        "chip_snacks": "Snacks im August",
        "chip_category": "Ausgaben nach Kategorie",
        "chip_expensive": "Teuerste Position",
        "end_heading": "Mitnehmen",
        "end_meta": "Die Zahlen oben sind Beispieldaten. Laden Sie sie herunter.",
        "download_sheet": "Als Tabelle herunterladen",
        "download_csv": "CSV herunterladen",
        "totals_checked": ("Jede Summe wird im Code nachgerechnet, damit die Zahlen stimmen."),
        "tech_heading": "Technik",
        "hosted_ai": "Gehostete KI-API",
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
        "find_me": "Finden Sie mich auf",
        "footer_role": (
            "Senior AI Engineer · KI-Lösungen für Dokumente · Ex-Zalando · M.Sc. TU Berlin"
        ),
        "item_one": "Position",
        "item_many": "Positionen",
        "answered_in": "Beantwortet in",
        "ask_empty": "Geben Sie zuerst eine Frage zu den Ausgaben ein.",
        "ask_unmatched": (
            "Dazu finde ich keine passende Ausgabenfrage für diese Belege. "
            "Nutzen Sie eine vorgeschlagene Frage oder eine Kategorie "
            "(Lebensmittel, Getränke, Snacks…)."
        ),
        "ask_limit": (
            "Diese Demo hat ihr Limit für den Moment erreicht. "
            "Bitte versuchen Sie es später erneut, oder buchen Sie ein kurzes Gespräch."
        ),
        "upload_operator": "Der Upload ist nur für eine Betreiber-Sitzung.",
        "across_receipts": "Aus Ihren {count} Belegen",
        "from_receipt": "Von {merchant}, {when}",
        "from_merchant": "Von {merchant}",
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


def category_label(name: str, lang: str) -> str:
    """Show a receipt category in the visitor language."""
    table = CATEGORY_LABELS[lang if lang in SUPPORTED_LANGS else "en"]
    key = name.strip().lower()
    return table.get(key, name)


_CHIP_KEYS = {
    "Snacks in August": "chip_snacks",
    "Spend per category": "chip_category",
    "Most expensive item": "chip_expensive",
}


def suggested_questions(lang: str) -> tuple[dict[str, str], ...]:
    """Keep the posted English question, and show the chip in the visitor language."""
    copy = page_copy(lang)
    rows: list[dict[str, str]] = []
    for item in SUGGESTED_QUESTIONS:
        key = _CHIP_KEYS[item["label"]]
        rows.append({"label": copy[key], "question": item["question"]})
    return tuple(rows)


_QUESTION_DISPLAY = {
    "How much did I spend on snacks in August?": {
        "en": "How much did I spend on snacks in August?",
        "de": "Wie viel habe ich im August für Snacks ausgegeben?",
    },
    "How much did I spend per category?": {
        "en": "How much did I spend per category?",
        "de": "Wie viel habe ich pro Kategorie ausgegeben?",
    },
    "What was the most expensive item?": {
        "en": "What was the most expensive item?",
        "de": "Was war die teuerste Position?",
    },
}


def display_question(question: str, lang: str) -> str:
    """Show a suggested question in the visitor language. Leave typed text as posted."""
    row = _QUESTION_DISPLAY.get(question)
    if row is None:
        return question
    return row[lang if lang in SUPPORTED_LANGS else "en"]
