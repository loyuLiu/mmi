"""章節樹構建輔助。

策略：以 path 深度優先順序建立嵌套，再遞迴按 sort_order 排序各層子節點；
如此 sort_order 欄位即為顯示順序，而 treebeard move() 僅用於變更父層。
"""
from .models import Section, SectionTranslation


def _build_from_nodes(nodes, lang=None) -> list:
    """構建章節樹。
    
    Args:
        nodes: 章節 queryset
        lang: 語言代碼（如 'en', 'zh-hans'），如果提供則返回該語言的翻譯標題
    """
    # 如果指定語言，預先載入所有翻譯
    translations_map = {}
    if lang:
        section_ids = [n.pk for n in nodes]
        translations = SectionTranslation.objects.filter(
            section_id__in=section_ids,
            language_code=lang
        ).values_list('section_id', 'title')
        translations_map = dict(translations)
    
    root: list[dict] = []
    stack: list[tuple[int, dict]] = []

    for n in nodes:
        # 如果有翻譯標題則使用翻譯，否則使用原文標題
        title = translations_map.get(n.pk, n.title)
        
        item = {
            "id": n.pk,
            "title": title,
            "original_title": n.title,  # 保留原文標題供參考
            "slug": n.slug,
            "sort_order": n.sort_order,
            "is_published": n.is_published,
            "depth": n.depth,
            "has_content": bool(n.content_html or n.content_markdown),
            "updated_at": n.updated_at,
            "children": [],
        }
        while stack and stack[-1][0] >= n.depth:
            stack.pop()
        if stack:
            stack[-1][1]["children"].append(item)
        else:
            root.append(item)
        stack.append((n.depth, item))

    _sort_recursive(root)
    return root


def _sort_recursive(nodes: list[dict]) -> None:
    nodes.sort(key=lambda c: c["sort_order"])
    for n in nodes:
        _sort_recursive(n["children"])


def build_section_tree(platform, lang=None) -> list:
    """整本文檔的章節樹。
    
    Args:
        platform: 文檔對象
        lang: 語言代碼（如 'en', 'zh-hans'），如果提供則返回該語言的翻譯標題
    """
    return _build_from_nodes(platform.sections.order_by("path"), lang=lang)


def build_section_subtree(section, lang=None) -> list:
    """以指定章節為根的子樹（含自身與所有後代）。分享「指定章節範圍」用。
    
    Args:
        section: 章節對象
        lang: 語言代碼（如 'en', 'zh-hans'），如果提供則返回該語言的翻譯標題
    """
    nodes = Section.objects.filter(
        platform=section.platform, path__startswith=section.path
    ).order_by("path")
    return _build_from_nodes(nodes, lang=lang)
