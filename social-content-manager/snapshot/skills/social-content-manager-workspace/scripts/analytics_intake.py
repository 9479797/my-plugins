"""Pure intake reconciliation: no Drive reads, writes, posting or inferred statistics."""
from datetime import date
from math import isfinite

METRICS = ("views", "reach", "saves", "shares", "clicks", "conversions")
KEY = ("source_id", "source_version", "publication_id", "platform", "account_id", "period_start", "period_end")

def record_key(row):
    if any(not isinstance(row.get(k), str) or not row[k].strip() for k in KEY):
        return None
    try:
        if date.fromisoformat(row["period_start"]) > date.fromisoformat(row["period_end"]):
            return None
    except ValueError:
        return None
    return tuple(row[k].strip() for k in KEY)

def values(row):
    """Normalized exports: flat counters or named measures, including signed deltas."""
    extra = row.get("metrics", {})
    if not isinstance(extra, dict):
        raise ValueError
    data = {}
    for key, value in list(row.items()) + list(extra.items()):
        if value is None or key in KEY + ("is_test", "metrics", "row_number", "source_row","user_id","author_id","phone","account_number"):
            continue
        if not isinstance(key, str) or not key.strip():
            raise ValueError
        if key in METRICS and (type(value) is not int or value < 0):
            raise ValueError
        if type(value) not in (int, float):
            if key in extra:
                raise ValueError
            continue
        if isinstance(value, float) and not isfinite(value):
            raise ValueError
        if key in data and data[key] != value:
            raise ValueError
        data[key] = value
    return data

def reconcile(existing, incoming):
    """Same source revision + publication + window = same record; never sum snapshots."""
    known = {}
    for row in existing:
        k = record_key(row)
        if k is not None:
            known.setdefault(k, []).append(row)
    result = []
    for incoming_row in incoming:
        row = {k:v for k,v in incoming_row.items() if k in KEY + METRICS + ("is_test","metrics") or (type(v) in (float,int) and k not in ("user_id","author_id","phone","account_number"))}
        k = record_key(row)
        if k is None:
            result.append({"status":"unmatched_or_incomplete"})
            continue
        if row.get("publication_id","").casefold().startswith("qa-") or row.get("is_test") is True:
            result.append({"status":"test_only"})
            continue
        try:
            metrics = values(row)
        except ValueError:
            result.append({"status":"invalid_metric"})
            continue
        if not metrics:
            result.append({"status":"no_metrics"})
            continue
        hits = known.get(k, [])
        if hits:
            try:
                same = len(hits) == 1 and values(hits[0]) == metrics
            except ValueError:
                same = False
            if same:
                result.append({"status":"duplicate"})
            else:
                result.append({"status":"review_conflict"})
            continue
        known[k] = [row]
        result.append({"status":"new_snapshot","row":row})
    return result
