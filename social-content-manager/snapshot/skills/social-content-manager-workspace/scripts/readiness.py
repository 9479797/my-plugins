"""Content readiness validation, independent of delivery or social integrations."""
from collections import Counter
import json, sys
from datetime import datetime

def present(v): return isinstance(v,str) and bool(v.strip()) and v==v.strip()
def norm(v): return str(v or "").strip().casefold()
MEDIA={"video","reels","shorts","clip","клип","видео","ролик","image","photo","carousel","фото","изображение","карусель"}
TEXT={"text","post","текст","текстовый пост","пост"}
def validate(rows):
    counts=Counter(r.get("publication_id") for r in rows)
    out=[]
    for r in rows:
        errors=[]
        for k in ("publication_id","content_id","idea_id","product_id","platform","account_id","format"):
            if not present(r.get(k)): errors.append("missing_"+k)
        if any(norm(r.get(k)).startswith("qa-") for k in ("publication_id","content_id","idea_id")) or r.get("is_test") is True or "не публиковать" in norm(r.get("title")): errors.append("test_only")
        if counts[r.get("publication_id")] > 1: errors.append("duplicate_publication_id")
        fmt=norm(r.get("format"))
        if fmt not in MEDIA | TEXT: errors.append("format_needs_classification")
        if fmt in TEXT and not present(r.get("text")): errors.append("text_missing")
        if fmt in MEDIA and (not present(r.get("media_id")) or not present(r.get("media_version")) or r.get("media_verified") is not True): errors.append("media_missing_or_unverified")
        if r.get("caption_required") is True and not present(r.get("text")): errors.append("caption_missing")
        if norm(r.get("production_status")) not in {"ready","готово","согласовано","approved"}: errors.append("production_not_ready")
        if not present(r.get("revision")) or r.get("revision")!=r.get("approved_revision"): errors.append("approval_revision_mismatch")
        if r.get("strategy_current") is not True: errors.append("strategy_needs_review")
        for k in ("channel_verified","rights_checked","required_checks_passed"):
            if r.get(k) is not True: errors.append(k)
        if r.get("scheduled_at"):
            try:
                dt=datetime.fromisoformat(r["scheduled_at"])
                if dt.utcoffset() is None: raise ValueError()
            except (TypeError,ValueError): errors.append("invalid_datetime")
        if norm(r.get("publication_status")) in {"опубликовано","опубликована","опубликован","published","отменено","отменена","отменён","отменен","cancelled","canceled"}: errors.append("already_final")
        out.append({"publication_id":r.get("publication_id"),"ready":not errors,"errors":errors})
    return out
if __name__=="__main__":
    print(json.dumps(validate(json.load(sys.stdin)),ensure_ascii=False,indent=2))
