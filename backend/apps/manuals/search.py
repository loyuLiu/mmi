"""文檔內關鍵字搜索（pg_trgm 三元組）。

- 過濾：title / content_markdown 任一包含關鍵字（ILIKE，由 gin_trgm_ops 索引加速）
- 排序：GREATEST(similarity(title, kw), similarity(content, kw))
- 高亮：擷取關鍵字周圍片段，以 <mark> 包裹命中
"""
import re

from django.db.models import Q
from django.db.models.expressions import RawSQL

from .models import Section, SectionTranslation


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


def search_sections(platform_id, keyword, limit=20, scope_path=None, lang=None):
    kw = (keyword or "").strip()
    if not kw:
        return []

    qs = Section.objects.filter(platform_id=platform_id)
    if scope_path:
        qs = qs.filter(path__startswith=scope_path)

    # 如果指定了語言且不是預設語言，搜索翻譯內容
    if lang:
        from .models import Platform
        platform = Platform.objects.filter(pk=platform_id).first()
        if platform and lang != platform.default_language:
            # 找出包含關鍵字的翻譯對應的 section ID
            translation_section_ids = SectionTranslation.objects.filter(
                section__platform_id=platform_id,
                language_code=lang,
            ).filter(
                Q(title__icontains=kw) | Q(content_markdown__icontains=kw)
            ).values_list('section_id', flat=True)
            
            # 合併原始內容和翻譯內容的搜索結果
            qs = qs.filter(
                Q(title__icontains=kw) | 
                Q(content_markdown__icontains=kw) |
                Q(pk__in=translation_section_ids)
            )
        else:
            qs = qs.filter(Q(title__icontains=kw) | Q(content_markdown__icontains=kw))
    else:
        qs = qs.filter(Q(title__icontains=kw) | Q(content_markdown__icontains=kw))

    qs = qs.annotate(
        score=RawSQL(
            "GREATEST(similarity(title, %s), similarity(content_markdown, %s))",
            [kw, kw],
        )
    ).order_by("-score", "depth", "sort_order")[:limit]

    # 預加載翻譯
    translations_map = {}
    if lang:
        section_ids = [s.id for s in qs]
        translations = SectionTranslation.objects.filter(
            section_id__in=section_ids,
            language_code=lang,
        )
        for t in translations:
            translations_map[t.section_id] = t

    results = []
    for s in qs:
        # 使用翻譯的標題和內容（如果有）
        trans = translations_map.get(s.id)
        display_title = trans.title if trans and trans.title else s.title
        content = trans.content_markdown if trans and trans.content_markdown else (s.content_markdown or "")
        
        if kw.lower() in content.lower():
            snippet = highlight(content, kw)
        else:
            snippet = highlight(display_title, kw)
        results.append(
            {
                "id": s.id,
                "title": display_title,
                "score": round(float(s.score or 0), 3),
                "snippet": snippet,
            }
        )
    return results
