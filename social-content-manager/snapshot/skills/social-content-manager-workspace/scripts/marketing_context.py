"""Pure local inventory comparison. No network or external writes."""
import json, sys

FIELDS = ("title", "parent_ids", "modified_time", "revision", "checksum")
def indexed(items):
    result = {}
    for item in items:
        key = item.get("id")
        if not isinstance(key, str) or not key.strip() or key != key.strip() or key in result:
            raise ValueError("Invalid or duplicate file ID")
        result[key] = {**item, "parent_ids": sorted(set(item.get("parent_ids") or []))}
    return result

def compare_inventory(previous, current, complete):
    if complete is not True:
        return {"complete": False, "changes": [], "replace_snapshot": False}
    before, after = indexed(previous), indexed(current)
    changes=[]
    for key in sorted(before.keys() | after.keys()):
        if key not in before:
            changes.append({"id":key,"type":"new","review":True})
        elif key not in after:
            changes.append({"id":key,"type":"not_found","review":True})
        else:
            fields=[name for name in FIELDS if before[key].get(name)!=after[key].get(name)]
            if fields:
                changes.append({"id":key,"type":"changed","fields":fields,"review":True})
            elif not any(after[key].get(k) for k in ("modified_time","revision","checksum")):
                changes.append({"id":key,"type":"version_unknown","review":True})
    return {"complete":True,"changes":changes,"replace_snapshot":True}

def affected(rows, changed_ids, changed_products=()):
    ids, products=set(changed_ids),set(changed_products)
    return [r["publication_id"] for r in rows if
        str(r.get("publication_status","")).strip().casefold() not in {"опубликовано","published","отменено","cancelled"}
        and (set(r.get("source_ids",[])) & ids or r.get("product_id") in products)]

if __name__=="__main__":
    d=json.load(sys.stdin)
    print(json.dumps(compare_inventory(d["previous"],d["current"],d.get("complete")),ensure_ascii=False,indent=2))
