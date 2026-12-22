"""Pure intake reconciliation: no Drive reads, writes, posting or inferred statistics."""
from datetime import date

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

def reconcile(existing, incoming):
    """Same source revision + publication + window = same record; never sum snapshots."""
    known = {}
    for row in existing:
        k = record_key(row)
        if k is not None:
            known.setdefault(k, []).append(row)
    result = []
    for incoming_row in incoming:
        row = {k:v for k,v in incoming_row.items() if k not in ("comments","reviews")}
        k = record_key(row)
        if k is None:
            result.append({"status":"unmatched_or_incomplete"})
            continue
        if row.get("publication_id","").casefold().startswith("qa-") or row.get("is_test") is True:
            result.append({"status":"test_only"})
            continue
        metrics = {m:row.get(m) for m in METRICS}
        if any(v is not None and (isinstance(v,bool) or not isinstance(v,int) or v<0) for v in metrics.values()):
            result.append({"status":"invalid_metric"})
            continue
        if not any(v is not None for v in metrics.values()):
            result.append({"status":"no_metrics"})
            continue
        hits = known.get(k, [])
        if hits:
            if len(hits) == 1 and all(hits[0].get(m) == metrics[m] for m in METRICS):
                result.append({"status":"duplicate"})
            else:
                result.append({"status":"review_conflict"})
            continue
        known[k] = [row]
        result.append({"status":"new_snapshot","row":row})
    return result
