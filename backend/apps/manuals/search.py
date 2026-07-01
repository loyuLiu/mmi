"""文檔內關鍵字搜索（pg_trgm 三元組）。

- 過濾：title / content_markdown 任一包含關鍵字（ILIKE，由 gin_trgm_ops 索引加速）
- 排序：GREATEST(similarity(title, kw), similarity(content, kw))
- 高亮：擷取關鍵字周圍片段，以 <mark> 包裹命中
"""
import re

from django.db.models import Q
from django.db.models.expressions import RawSQL

from .models import Section


def highlight(text: str, keyword: str, window: int = 60) -> str:
    if not text:
        return ""
    kw = keyword.strip()
    if not kw:
        return text[: window * 2]
    idx = text.lower().find(kw.lower())
    if idx < 0:
        return text[: window * 2]
    start = max(0, idx - window)
    end = min(len(text), idx + len(kw) + window)
    snippet = text[start:end]
    if start > 0:
        snippet = "…" + snippet
    if end < len(text):
        snippet = snippet + "…"
    pattern = re.compile(re.escape(kw), re.IGNORECASE)
    return pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", snippet)


def search_sections(platform_id, keyword, limit=20, scope_path=None):
    kw = (keyword or "").strip()
    if not kw:
        return []

    qs = Section.objects.filter(platform_id=platform_id)
    if scope_path:
        qs = qs.filter(path__startswith=scope_path)

    qs = (
        qs.filter(Q(title__icontains=kw) | Q(content_markdown__icontains=kw))
        .annotate(
            score=RawSQL(
                "GREATEST(similarity(title, %s), similarity(content_markdown, %s))",
                [kw, kw],
            )
        )
        .order_by("-score", "depth", "sort_order")
    )[:limit]

    results = []
    for s in qs:
        content = s.content_markdown or ""
        if kw.lower() in content.lower():
            snippet = highlight(content, kw)
        else:
            snippet = highlight(s.title, kw)
        results.append(
            {
                "id": s.id,
                "title": s.title,
                "score": round(float(s.score or 0), 3),
                "snippet": snippet,
            }
        )
    return results
