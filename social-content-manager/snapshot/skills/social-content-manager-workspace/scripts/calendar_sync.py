"""Pure reconciliation of normalized schedule values; no Google calls."""
from datetime import datetime

def reconcile(baseline, sheet, calendar, sheet_changed_at=None, event_changed_at=None):
    """Values are canonical local date-time/all-day strings, None means absent.
    Timestamps must be reliable per-field, timezone aware ISO strings.
    Never infer a winner from a file-wide modified time.
    """
    if sheet == calendar:
        return ("unchanged" if sheet == baseline else "checkpoint", sheet)
    if baseline is None:
        if sheet is not None and calendar is None:
            return ("create_event_if_unique", sheet)
        return ("review_missing_baseline", None)
    if sheet is None or calendar is None:
        return ("review_missing", None)
    if sheet == baseline:
        return ("update_sheet", calendar)
    if calendar == baseline:
        return ("update_calendar", sheet)
    try:
        s=datetime.fromisoformat(sheet_changed_at)
        c=datetime.fromisoformat(event_changed_at)
        if s.utcoffset() is None or c.utcoffset() is None or s == c:
            return ("review_both_changed", None)
        return ("update_calendar", sheet) if s > c else ("update_sheet", calendar)
    except (TypeError, ValueError):
        return ("review_both_changed", None)
