"""Brand shell: kit header, icons, theme, and the operator flag."""

from __future__ import annotations

from pathlib import Path

BOOKING_URL = (
    "https://calendar.google.com/calendar/appointments/schedules/"
    "AcZssZ3r5LJ7bPLsMMNRH2fcH9DkzDNTf8oA8XIg0NX9aNpoKezPGMN2Z2OTD-baqG9XoB5vfehzJnzt"
    "?gv=true"
)
BOOKING_LINK = f'href="{BOOKING_URL}" target="_blank" rel="noopener noreferrer"'


def _exit_tag(html: str) -> str:
    """Return the opening tag of the header exit link."""
    start = html.find('id="demo-exit"')
    assert start != -1
    open_at = html.rfind("<a", 0, start)
    return html[open_at : html.find(">", start) + 1]


def test_page_links_the_three_icons_and_no_google_fonts(client) -> None:
    html = client.get("/").text
    assert 'rel="icon"' in html
    assert 'type="image/svg+xml"' in html
    assert "demo-kit/favicon.svg" in html
    assert 'type="image/png"' in html
    assert 'sizes="32x32"' in html
    assert "demo-kit/favicon-32.png" in html
    assert 'rel="apple-touch-icon"' in html
    assert "demo-kit/apple-touch-icon.png" in html
    assert 'name="theme-color"' in html
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html
    assert "fonts.google.com" not in html
    for name in ("favicon.svg", "favicon-32.png", "apple-touch-icon.png"):
        icon = client.get(f"/demo-kit/{name}")
        assert icon.status_code == 200


def test_header_uses_the_wordmark_product_and_footer(client) -> None:
    html = client.get("/").text
    assert "RoxanaTapia" in html
    assert 'class="dk-wordmark-dev">.dev' in html
    assert 'class="dk-product">Receipt Intelligence' in html
    assert "Portfolio demo · fictional business · sample data" in html
    assert 'class="dk-exit"' in html
    assert html.index('id="theme-toggle"') < html.index('id="demo-exit"')
    assert 'id="demo-exit" href="https://roxanatapia.dev/"' in html
    assert 'class="dk-exit-visitor">Back to portfolio</span>' in html
    assert 'class="dk-exit-ops">Log out</span>' in html
    assert "Exit demo" not in html
    assert "/invite/exit" not in html
    assert "/ops/logout" not in html
    exit_tag = _exit_tag(html)
    assert "target=" not in exit_tag
    assert "btn-primary" not in exit_tag
    css = client.get("/demo-kit/demo-kit.css").text
    assert ".dk-exit-ops {\n  display: none;" in css
    assert 'html[data-operator="true"] .dk-exit-visitor {\n  display: none;' in css
    assert 'html[data-operator="true"] .dk-exit-ops {\n  display: inline;' in css
    assert ".dk-exit {\n  min-height: 40px;\n  padding: 0 14px;" in css
    footer = html.split('class="dk-footer-slot"', 1)[1].split("</footer>", 1)[0]
    assert "Find me on" in footer
    tagline = "Senior AI Engineer · AI engineering for documents · Ex-Zalando · M.Sc. TU Berlin"
    assert tagline in footer
    assert footer.count("<a ") == 6
    assert 'href="https://github.com/RoxanaTapia"' in footer
    assert 'href="https://www.upwork.com/freelancers/~0198a95f67e66da023"' in footer
    assert 'href="https://www.linkedin.com/in/roxana-tapia/"' in footer
    assert "Built by Roxana Tapia" not in footer
    assert "How it's built" not in footer
    assert "Book a call" not in footer
    assert html.count('href="https://roxanatapia.dev/"') == 2
    assert "demo-kit/theme-init.js" in html
    assert "demo-kit/theme.js" in html
    assert "demo-kit/motion.js" in html
    assert "demo-kit/demo-kit.css" in html
    assert "demo-kit/ops-heartbeat.js" not in html
    assert "data-operator" not in html
    assert 'class="dk-enter"' in html


def test_end_card_book_a_call_opens_the_booking_page(client) -> None:
    html = client.post(
        "/ask",
        data={
            "question": "How much did I spend on snacks in August?",
            "start": "2026-07-01",
            "end": "2026-08-31",
        },
    ).text
    assert 'id="end-card"' in html
    assert f'<a class="btn" {BOOKING_LINK}>Book a call</a>' in html
    end = html.split('id="end-card"', 1)[1].split("</section>", 1)[0]
    assert "Want this for your workflow?" in end
    assert end.index("Download as spreadsheet") < end.index("Download CSV")
    assert end.index("Download CSV") < end.index("Want this for your workflow?")
    assert end.index("Want this for your workflow?") < end.index("Book a call")
    export = end.split('class="export-actions"', 1)[1].split('class="convert-cta"', 1)[0]
    assert "Book a call" not in export
    assert export.count("<a ") == 2
    assert export.count('class="btn-secondary"') == 2
    assert 'class="btn"' not in export
    assert end.count('class="btn"') == 1
    assert html.count(BOOKING_LINK) == 1
    assert 'href="https://roxanatapia.dev/">Book a call</a>' not in html
    assert "Exit demo" not in html
    assert "/invite/exit" not in html
    assert "or leave the demo" not in html


def test_operator_header_sets_the_flag_and_loads_the_heartbeat(client) -> None:
    html = client.get("/", headers={"X-Ops-Ok": "1"}).text
    assert 'data-operator="true"' in html
    assert 'id="demo-exit" href="/ops/logout"' in html
    assert 'class="dk-exit-ops">Log out</span>' in html
    assert 'class="dk-exit-visitor">Back to portfolio</span>' in html
    assert "demo-kit/ops-heartbeat.js" in html
    assert "Exit demo" not in html
    assert html.count('href="https://roxanatapia.dev/"') == 1
    theme = client.get("/demo-kit/theme.js")
    assert theme.status_code == 200
    assert 'link.setAttribute("href", "/ops/logout")' in theme.text


def test_operator_header_ignores_an_explicit_no(client) -> None:
    html = client.get("/", headers={"X-Ops-Ok": "false"}).text
    assert "data-operator" not in html
    assert "ops-heartbeat.js" not in html
    assert 'id="demo-exit" href="https://roxanatapia.dev/"' in html
    assert 'href="/invite/exit"' not in html
    assert "/ops/logout" not in html


def test_unsaved_theme_defaults_to_light() -> None:
    """No saved choice is light. A saved auto still follows the device."""
    kit = Path(__file__).resolve().parents[2] / "vendor" / "demo-kit"
    init = (kit / "theme-init.js").read_text(encoding="utf-8")
    menu = (kit / "theme.js").read_text(encoding="utf-8")

    assert "Default is light" in init
    assert '? stored : "light"' in init
    assert '? stored : "auto"' not in init
    assert "(prefers-color-scheme: dark)" in init
    assert 'fromCookie === "auto"' in init
    assert 'var COOKIE = "rt_theme"' in init
    assert 'var STORAGE = "theme"' in init
    assert 'return "light";' in menu
    assert 'return "auto";' not in menu
    assert 'var COOKIE = "rt_theme"' in menu
    assert 'var STORAGE = "theme"' in menu
    assert "localStorage.setItem(STORAGE, picked)" in menu


def test_kit_uses_the_blush_navy_tokens(client) -> None:
    css = client.get("/demo-kit/demo-kit.css").text
    assert "--color-accent: #101E40;" in css
    assert "--color-cta: #101E40;" in css
    assert "--color-mark: #101E40;" in css
    assert "--color-warning: #8A4B00;" in css
    assert "--color-warning-bg: #FFF6E8;" in css
    assert "--color-eyebrow: #AA4A46;" in css
    assert ".dk-wordmark-dev {\n  color: var(--color-eyebrow);" in css
    assert "--color-bg: #FDF8F7;" in css
    assert "--color-tint: #FCE6E3;" in css
    assert "#C23E4B" not in css
    init = client.get("/demo-kit/theme-init.js").text
    assert "#0E1629" in init
    assert "#0E1A24" not in init
    assert ':root[data-theme="dark"] .dk-mark' in css
    assert "filter: brightness(0) invert(0.96);" in css


def test_kit_fonts_are_same_origin(client) -> None:
    css = client.get("/demo-kit/demo-kit.css")
    assert css.status_code == 200
    text = css.text
    assert 'url("fonts/plus-jakarta-sans-latin.woff2")' in text
    assert "fonts.googleapis.com" not in text
    assert "fonts.gstatic.com" not in text
    for name in ("fonts/plus-jakarta-sans-latin.woff2",):
        font = client.get(f"/demo-kit/{name}")
        assert font.status_code == 200
        assert font.headers["content-type"].startswith("font/woff2")
        assert len(font.content) > 100
