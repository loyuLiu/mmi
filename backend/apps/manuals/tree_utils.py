"""章節樹構建輔助。

策略：以 path 深度優先順序建立嵌套，再遞迴按 sort_order 排序各層子節點；
如此 sort_order 欄位即為顯示順序，而 treebeard move() 僅用於變更父層。
"""
from .models import Section


def _build_from_nodes(nodes) -> list:
    root: list[dict] = []
    stack: list[tuple[int, dict]] = []

    for n in nodes:
        item = {
            "id": n.pk,
            "title": n.title,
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


def build_section_tree(platform) -> list:
    """整本文檔的章節樹。"""
    return _build_from_nodes(platform.sections.order_by("path"))


def build_section_subtree(section) -> list:
    """以指定章節為根的子樹（含自身與所有後代）。分享「指定章節範圍」用。"""
    nodes = Section.objects.filter(
        platform=section.platform, path__startswith=section.path
    ).order_by("path")
    return _build_from_nodes(nodes)
