"""Keep the visitor on the step they already reached."""

from __future__ import annotations


def parse_posted_step(raw: str | int | None) -> int | None:
    """Return 1, 2, or 3 when an extract form posted the stepper's current step."""
    if raw is None:
        return None
    text = str(raw).strip()
    if text not in {"1", "2", "3"}:
        return None
    return int(text)


def choose_flow_step(
    *,
    answer: dict | None,
    qa_error: str | None,
    ingest_ok: bool,
    panel_receipt: dict | None,
    preserve_step: int | None,
) -> tuple[int, str]:
    """Pick the stepper and the scroll target for this render."""
    if answer or qa_error:
        scroll_target = "ask-answer"
        flow_step = 3
    elif ingest_ok or panel_receipt:
        scroll_target = "live-ingest" if ingest_ok else ""
        flow_step = 2
    else:
        scroll_target = ""
        flow_step = 1
    # A second extract re-renders the page. Keep a later step the visitor
    # already reached, and keep whatever they typed in the question box.
    kept = parse_posted_step(preserve_step)
    if kept is not None and kept > flow_step:
        flow_step = kept
        if kept >= 3:
            scroll_target = ""
    return flow_step, scroll_target
