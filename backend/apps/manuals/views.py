from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.permissions import IsEditor, IsSuperAdmin

from .models import (
    Platform, PlatformTranslation, Section, SectionTranslation,
    UserPlatformAccess, Changelog, ChangelogTranslation,
    CustomerSupport, CustomerSupportTranslation
)
from .permissions import CanEditPlatform, get_user_platforms
from .search import search_sections
from .serializers import (
    AccessBulkSerializer,
    AccessGrantSerializer,
    ChangelogSerializer,
    ChangelogTranslationSerializer,
    CustomerSupportSerializer,
    CustomerSupportTranslationSerializer,
    MoveSectionSerializer,
    PlatformSerializer,
    PlatformTranslationSerializer,
    ReorderSerializer,
    SectionDetailSerializer,
    SectionTranslationSerializer,
)
from .tree_utils import build_section_tree


class PlatformViewSet(viewsets.ModelViewSet):
    """平臺文檔 CRUD。

    - 讀取：讀者僅見被授權的文檔；編輯/超管可見全部（get_user_platforms 過濾）。
    - 寫入：僅編輯及以上。
    """

    serializer_class = PlatformSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["title", "description"]
    ordering_fields = ["sort_order", "created_at", "title"]
    filterset_fields = ["is_published"]

    def get_queryset(self):
        return get_user_platforms(self.request.user)

    def get_object(self):
        """支援以 id 或 slug 查詢單一文檔。"""
        lookup = self.kwargs.get(self.lookup_field, "")
        qs = self.get_queryset()
        obj = qs.filter(pk=lookup).first() if lookup.isdigit() else qs.filter(slug=lookup).first()
        if obj is None:
            raise Http404("文檔不存在或無權限。")
        self.check_object_permissions(self.request, obj)
        return obj

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy", "reorder"}:
            return [IsEditor()]
        if self.action == "access":
            return [IsSuperAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["get"])
    def tree(self, request, pk=None):
        """取得該文檔的章節目錄樹（嵌套結構，不含正文）。
        
        Query params:
            lang: 語言代碼（如 'en', 'zh-hans'），如果提供則返回該語言的翻譯標題
        """
        platform = self.get_object()
        lang = request.query_params.get("lang")
        return Response(build_section_tree(platform, lang=lang))

    @action(detail=True, methods=["get"])
    def search(self, request, pk=None):
        """文檔內關鍵字搜索（讀者僅能搜索有權限的文檔）。"""
        platform = self.get_object()
        q = request.query_params.get("q", "").strip()
        lang = request.query_params.get("lang")
        results = search_sections(platform.pk, q, lang=lang) if q else []
        return Response({"query": q, "results": results})

    @action(detail=True, methods=["post"])
    def reorder(self, request, pk=None):
        """批次重排章節（拖拽排序/換層）。items: [{id, parent, sort_order}]。"""
        platform = self.get_object()
        if not CanEditPlatform().has_object_permission(request, self, platform):
            return Response(
                {"detail": "你對該文檔沒有編輯權限。"}, status=status.HTTP_403_FORBIDDEN
            )
        s = ReorderSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        items = s.validated_data["items"]

        # 第一階段：處理父層變更（treebeard move）
        for it in items:
            node = get_object_or_404(Section, pk=it["id"], platform=platform)
            new_parent = it.get("parent")
            if new_parent is not None and new_parent.platform_id != platform.pk:
                return Response(
                    {"detail": "不能跨文檔移動章節。"}, status=status.HTTP_400_BAD_REQUEST
                )
            cur_parent = node.get_parent()
            new_id = new_parent.pk if new_parent else None
            cur_id = cur_parent.pk if cur_parent else None
            if new_id != cur_id:
                if new_parent is None:
                    anchor = (
                        Section.get_root_nodes()
                        .filter(platform=platform)
                        .exclude(pk=node.pk)
                        .last()
                    )
                    if anchor:
                        node.move(anchor, pos="right")
                else:
                    node.move(new_parent, pos="last-child")
                node.refresh_from_db()

        # 第二階段：統一更新 sort_order
        for it in items:
            Section.objects.filter(pk=it["id"], platform=platform).update(
                sort_order=it["sort_order"]
            )

        return Response(build_section_tree(platform))

    # ---------- 授權管理 ----------
    @action(detail=True, methods=["get", "put"], url_path="access")
    def access(self, request, pk=None):
        """列出(GET) / 批次覆寫(PUT) 該文檔的用戶授權。

        PUT body: {"grants": [{"user": <id>, "can_edit": <bool>}, ...]}
        會以整份清單覆寫：未在清單者撤銷、新增者建立、既存者更新 can_edit。
        """
        platform = self.get_object()

        if request.method == "GET":
            qs = platform.user_access.select_related("user")
            return Response(AccessGrantSerializer(qs, many=True).data)

        s = AccessBulkSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        grants = {g["user"]: g["can_edit"] for g in s.validated_data["grants"]}

        valid_user_ids = set(User.objects.filter(pk__in=grants.keys()).values_list("pk", flat=True))

        existing = {a.user_id: a for a in platform.user_access.all()}
        # 撤銷未在清單者
        for uid, acc in existing.items():
            if uid not in grants:
                acc.delete()
        # 新增 / 更新
        for uid, can_edit in grants.items():
            if uid not in valid_user_ids:
                continue
            acc, created = UserPlatformAccess.objects.get_or_create(
                user_id=uid, platform=platform, defaults={"can_edit": can_edit}
            )
            if not created and acc.can_edit != can_edit:
                acc.can_edit = can_edit
                acc.save(update_fields=["can_edit"])

        qs = platform.user_access.select_related("user")
        return Response(AccessGrantSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"], url_path="export-pdf")
    def export_pdf(self, request, pk=None):
        """導出文檔為 PDF。

        POST body: {"language": "zh-hant"}
        返回 PDF 文件流（含封面 Logo、目錄大綱、書籤）。
        """
        from django.http import HttpResponse
        from weasyprint import HTML

        platform = self.get_object()
        lang = request.data.get("language", platform.default_language)

        # 根據語言選擇字體
        if lang in ("en", "pt", "es", "fr", "de", "it", "ru", "ja", "ko"):
            font_family = '"Inter", "Noto Sans", sans-serif'
            title_font = '"Inter", "Noto Sans", sans-serif'
        elif lang in ("zh-hant",):
            font_family = '"Noto Sans CJK TC", "Noto Sans TC", sans-serif'
            title_font = '"Noto Sans CJK TC", "Noto Sans TC", sans-serif'
        else:
            font_family = '"Noto Sans CJK SC", "Noto Sans SC", sans-serif'
            title_font = '"Noto Sans CJK SC", "Noto Sans SC", sans-serif'

        # Logo URL
        logo_url = ""
        if platform.logo:
            logo_path = platform.logo
            if logo_path.startswith("/media/"):
                logo_path = logo_path[7:]
            elif logo_path.startswith("media/"):
                logo_path = logo_path[6:]
            logo_url = request.build_absolute_uri(f"/media/{logo_path}")

        # 獲取所有章節（按排序）
        sections = list(
            Section.objects.filter(platform=platform, is_published=True).order_by(
                "path", "sort_order"
            )
        )

        # 獲取平臺翻譯（封面標題和描述）
        platform_title = platform.title
        platform_desc = platform.description
        # 總是嘗試獲取該語言的翻譯（包括預設語言）
        plat_trans = PlatformTranslation.objects.filter(
            platform=platform, language_code=lang
        ).first()
        if plat_trans:
            platform_title = plat_trans.title or platform_title
            platform_desc = plat_trans.description or platform_desc

        # 構建目錄條目（帶自動編號，頂層用中文數字）
        cn_nums = "一二三四五六七八九十"
        def _section_num(depth, counters):
            """生成章節編號：頂層 一、；子層 1.1、1.1.1、"""
            if depth == 1:
                n = counters[0]
                c = cn_nums[n - 1] if 1 <= n <= len(cn_nums) else str(n)
                return f"{c}、"
            return ".".join(str(counters[i]) for i in range(depth)) + "、"

        toc_items = []
        counters = [0, 0, 0, 0, 0, 0]  # 支持最多 6 層
        for section in sections:
            title = section.title
            # 總是嘗試獲取該語言的翻譯
            translation = section.translations.filter(language_code=lang).first()
            if translation and translation.title:
                title = translation.title
            depth = section.depth
            # 更新當前層級計數器
            counters[depth - 1] += 1
            # 重置更深層級的計數器
            for i in range(depth, len(counters)):
                counters[i] = 0
            num = _section_num(depth, counters)
            toc_items.append(
                f'<div class="toc-item toc-depth-{depth}">'
                f'<span class="toc-num">{num}</span>'
                f'<a href="#sec-{section.pk}">{self._escape(title)}</a></div>'
            )

        toc_html = "\n".join(toc_items)

        # 目錄標題翻譯
        toc_title_map = {
            "zh-hans": "目录",
            "en": "Table of Contents",
            "pt": "Índice",
        }
        toc_title = toc_title_map.get(lang, "目錄")

        # 構建正文條目（帶編號）
        body_sections = []
        counters = [0, 0, 0, 0, 0, 0]
        for section in sections:
            title = section.title
            content_html = section.content_html

            # 總是嘗試獲取該語言的翻譯
            translation = section.translations.filter(language_code=lang).first()
            if translation:
                title = translation.title or title
                content_html = translation.content_html or content_html

            depth = section.depth
            tag = f"h{min(depth + 1, 3)}"
            escaped_title = self._escape(title)

            # 更新編號
            counters[depth - 1] += 1
            for i in range(depth, len(counters)):
                counters[i] = 0
            num = _section_num(depth, counters)

            body_sections.append(
                f'    <{tag} id="sec-{section.pk}">'
                f'<span class="sec-num">{num}</span> {escaped_title}</{tag}>'
            )
            if content_html:
                body_sections.append(f"    <div>{content_html}</div>")

        body_html = "\n".join(body_sections)

        # Logo HTML
        logo_html = ""
        if logo_url:
            logo_html = f'<img src="{logo_url}" class="cover-logo" />'

        # 封面版權
        cover_footer_html = ""
        if platform.footer_copyright:
            import datetime
            year = datetime.datetime.now().year
            cover_footer_html = f'<div class="cover-footer">&copy; {year} {self._escape(platform.footer_copyright)}</div>'

        # 版權（正文最後）
        footer_html = ""
        if platform.footer_copyright:
            footer_html = f"""
    <div class="footer">
        &copy; {self._escape(platform.footer_copyright)}
    </div>"""

        # 完整 HTML
        html_content = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
    <meta charset="utf-8">
    <style>
        @page {{
            size: A4;
            margin: 2cm 1.8cm;
            @bottom-center {{
                content: counter(page);
                font-size: 9pt;
                color: #86909c;
            }}
        }}
        body {{
            font-family: {font_family};
            font-size: 10.5pt;
            line-height: 1.75;
            color: #1f2329;
        }}
        /* ---- 封面 ---- */
        .cover {{
            text-align: center;
            padding-top: 80pt;
            padding-bottom: 60pt;
            page-break-after: always;
            position: relative;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }}
        .cover-logo {{
            max-width: 160pt;
            max-height: 80pt;
            object-fit: contain;
            margin-bottom: 24pt;
        }}
        .cover-title {{
            font-family: {title_font};
            font-size: 26pt;
            font-weight: bold;
            color: #1f2329;
            margin-bottom: 16pt;
        }}
        .cover-desc {{
            font-size: 12pt;
            color: #86909c;
            margin-top: 8pt;
        }}
        .cover-footer {{
            margin-top: 80pt;
            font-size: 9pt;
            color: #86909c;
            text-align: center;
        }}
        /* ---- 目錄 ---- */
        .toc-page {{
            page-break-after: always;
        }}
        .toc-heading {{
            font-family: {title_font};
            font-size: 18pt;
            font-weight: bold;
            color: #1f2329;
            border-bottom: 2pt solid #4080ff;
            padding-bottom: 6pt;
            margin-bottom: 16pt;
            bookmark-level: 1;
            bookmark-label: "目錄";
        }}
        .toc-item {{
            margin: 2pt 0;
            line-height: 2;
            border-bottom: 0.3pt dotted #e5e6eb;
        }}
        .toc-num {{
            display: inline-block;
            width: 48pt;
            text-align: right;
            margin-right: 8pt;
            color: #4080ff;
            font-weight: 600;
        }}
        .toc-item a {{
            color: #1f2329;
            text-decoration: none;
        }}
        /* 一級目錄 */
        .toc-depth-1 {{
            padding-left: 0pt;
            font-size: 12pt;
            font-weight: 600;
            margin-top: 8pt;
        }}
        .toc-depth-1 .toc-num {{
            width: 36pt;
        }}
        /* 二級目錄 */
        .toc-depth-2 {{
            padding-left: 30pt;
            font-size: 11pt;
        }}
        .toc-depth-2 .toc-num {{
            width: 42pt;
            color: #606266;
        }}
        /* 三級目錄 */
        .toc-depth-3 {{
            padding-left: 60pt;
            font-size: 10pt;
            color: #4e5969;
        }}
        .toc-depth-3 .toc-num {{
            width: 48pt;
            color: #86909c;
            font-weight: 400;
        }}
        /* 四級及更深層 */
        .toc-depth-4, .toc-depth-5, .toc-depth-6 {{
            padding-left: {(4 - 1) * 30}pt;
            font-size: 9.5pt;
            color: #86909c;
        }}
        /* ---- 正文 ---- */
        .sec-num {{
            color: #4080ff;
            margin-right: 6pt;
            font-weight: 600;
        }}
        h1 {{
            font-family: {title_font};
            font-size: 20pt;
            color: #1f2329;
            border-bottom: 2.5pt solid #4080ff;
            padding-bottom: 6pt;
            margin-top: 0;
            margin-bottom: 16pt;
            bookmark-level: 1;
            bookmark-label: content();
        }}
        h2 {{
            font-family: {title_font};
            font-size: 15pt;
            color: #1f2329;
            margin-top: 28pt;
            margin-bottom: 10pt;
            padding-bottom: 4pt;
            border-bottom: 0.5pt solid #e5e6eb;
            bookmark-level: 2;
            bookmark-label: content();
            bookmark-state: open;
        }}
        h3 {{
            font-family: {title_font};
            font-size: 12pt;
            color: #4e5969;
            margin-top: 20pt;
            margin-bottom: 8pt;
            bookmark-level: 3;
            bookmark-label: content();
        }}
        p {{
            margin: 6pt 0;
        }}
        img {{
            max-width: 100%;
            height: auto;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 8pt 0;
        }}
        th, td {{
            border: 0.5pt solid #d0d3d6;
            padding: 4pt 8pt;
            font-size: 10pt;
        }}
        th {{
            background: #f2f3f5;
            font-weight: bold;
        }}
        code, pre {{
            font-family: "Noto Sans Mono CJK SC", "Courier New", monospace;
            font-size: 9.5pt;
            background: #f7f8fa;
            padding: 1pt 3pt;
            border-radius: 2pt;
        }}
        pre {{
            padding: 8pt;
            border: 0.5pt solid #e5e6eb;
            white-space: pre-wrap;
            word-break: break-all;
        }}
        .footer {{
            margin-top: 40pt;
            padding-top: 8pt;
            border-top: 0.5pt solid #d0d3d6;
            font-size: 9pt;
            color: #86909c;
            text-align: center;
        }}
    </style>
</head>
<body>
    <!-- 封面 -->
    <div class="cover">
        {logo_html}
        <div class="cover-title">{self._escape(platform_title)}</div>
        {"<div class='cover-desc'>" + self._escape(platform_desc) + "</div>" if platform_desc else ""}
        {cover_footer_html}
    </div>

    <!-- 目錄 -->
    <div class="toc-page">
        <div class="toc-heading">{toc_title}</div>
        {toc_html}
    </div>

    <!-- 正文 -->
    {body_html}
    {footer_html}
</body>
</html>"""

        # 生成 PDF
        pdf_bytes = HTML(string=html_content, base_url=request.build_absolute_uri("/")).write_pdf()

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"{platform_title}_{lang}.pdf"
        import urllib.parse
        # 使用 URL 编码确保文件名安全，避免 Django 自动进行 RFC 2047 编码
        encoded_filename = urllib.parse.quote(filename)
        response["Content-Disposition"] = (
            f'attachment; filename="document.pdf"; filename*=UTF-8\'\'{encoded_filename}'
        )
        response["Access-Control-Expose-Headers"] = "Content-Disposition"
        return response

    @staticmethod
    def _escape(text):
        """輕量 HTML 轉義。"""
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )


class SectionViewSet(viewsets.ModelViewSet):
    """章節 CRUD + 移動。

    - 讀取：僅可存取所屬文檔有權限的章節。
    - 寫入（含 move）：需對該文檔有 can_edit 授權，或為編輯/超管。
    """

    serializer_class = SectionDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        accessible = get_user_platforms(user)
        return Section.objects.select_related("platform").filter(platform__in=accessible)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["lang"] = self.request.query_params.get("lang")
        return context

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy", "move"}:
            return [IsAuthenticated(), CanEditPlatform()]
        return [IsAuthenticated()]

    # ---------- 建立 ----------
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        platform = data["platform"]

        # 細粒度寫權限校驗
        if not CanEditPlatform().has_object_permission(request, self, platform):
            return Response(
                {"detail": "你對該文檔沒有編輯權限。"}, status=status.HTTP_403_FORBIDDEN
            )

        parent_id = request.data.get("parent")
        parent = None
        if parent_id:
            parent = get_object_or_404(Section, pk=parent_id, platform=platform)

        # sort_order 預設：附加到同層兄弟末尾（避免前端傳入超大值觸發整數溢位）
        sort_order = data.get("sort_order")
        if sort_order is None:
            sib_qs = Section.objects.filter(platform=platform)
            if parent is not None:
                sib_qs = sib_qs.filter(
                    path__startswith=parent.path, depth=parent.depth + 1
                )
            else:
                sib_qs = sib_qs.filter(depth=1)
            max_sib = sib_qs.order_by("-sort_order").first()
            sort_order = (max_sib.sort_order + 10) if max_sib else 0

        # treebeard MP_Node 必須經 add_root / add_child 建立以填入 path/depth/numchild
        node_fields = {
            "platform": platform,
            "title": data["title"],
            "content_html": data.get("content_html", ""),
            "content_markdown": data.get("content_markdown", ""),
            "sort_order": sort_order,
            "is_published": data.get("is_published", True),
            "updated_by": request.user,
        }
        if parent is not None:
            node = parent.add_child(**node_fields)
        else:
            node = Section.add_root(**node_fields)

        return Response(
            SectionDetailSerializer(node).data, status=status.HTTP_201_CREATED
        )

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    # ---------- 移動 / 重排 ----------
    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        node = self.get_object()  # 觸發 CanEditPlatform 物件級校驗
        s = MoveSectionSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        data = request.data
        parent = s.validated_data.get("parent")
        sort_order = s.validated_data.get("sort_order")

        # 跨文檔禁止
        if parent is not None and parent.platform_id != node.platform_id:
            return Response({"detail": "不能跨文檔移動章節。"}, status=status.HTTP_400_BAD_REQUEST)

        # 變更父層（僅當請求顯式帶 parent 鍵）
        if "parent" in data:
            cur_parent = node.get_parent()
            new_id = parent.pk if parent else None
            cur_id = cur_parent.pk if cur_parent else None
            if new_id != cur_id:
                if parent is None:
                    anchor = (
                        Section.get_root_nodes()
                        .filter(platform=node.platform_id)
                        .exclude(pk=node.pk)
                        .last()
                    )
                    if anchor:
                        node.move(anchor, pos="right")
                else:
                    node.move(parent, pos="last-child")
                # move 後路徑已變更，重新載入以免後續 save 覆寫
                node.refresh_from_db()

        # 排序：僅更新欄位，避免 save() 影響樹結構
        if sort_order is not None:
            Section.objects.filter(pk=node.pk).update(sort_order=sort_order)

        return Response(build_section_tree(node.platform))


class ChangelogViewSet(viewsets.ModelViewSet):
    """更新日志 CRUD。

    - 讀取：僅見有權限的文檔之日志。
    - 寫入：僅編輯及以上。
    """

    serializer_class = ChangelogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["platform"]
    ordering_fields = ["created_at"]
    search_fields = ["title", "content"]

    def get_queryset(self):
        user = self.request.user
        accessible = get_user_platforms(user)
        return Changelog.objects.filter(platform__in=accessible).select_related("platform", "created_by")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["lang"] = self.request.query_params.get("lang")
        return context

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsEditor()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class CustomerSupportViewSet(viewsets.ModelViewSet):
    """客服支援 CRUD。

    - 讀取：僅見有權限的文檔之客服支援。
    - 寫入：僅編輯及以上。
    """

    serializer_class = CustomerSupportSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["platform"]
    ordering_fields = ["created_at"]
    search_fields = ["contact_name", "phone", "email"]

    def get_queryset(self):
        user = self.request.user
        accessible = get_user_platforms(user)
        return CustomerSupport.objects.filter(platform__in=accessible).select_related("platform", "created_by")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["lang"] = self.request.query_params.get("lang")
        return context

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsEditor()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class PlatformTranslationViewSet(viewsets.ModelViewSet):
    """平臺文檔翻譯 CRUD。

    - 讀取：僅見有權限的文檔之翻譯。
    - 寫入：僅編輯及以上。
    """

    serializer_class = PlatformTranslationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["platform", "language_code"]

    def get_queryset(self):
        user = self.request.user
        accessible = get_user_platforms(user)
        return PlatformTranslation.objects.filter(
            platform__in=accessible
        ).select_related("platform", "updated_by")

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsEditor()]
        return [IsAuthenticated()]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class ChangelogTranslationViewSet(viewsets.ModelViewSet):
    """更新日志翻譯 CRUD。

    - 讀取：僅見有權限的文檔之更新日志翻譯。
    - 寫入：僅編輯及以上。
    """

    serializer_class = ChangelogTranslationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["changelog", "language_code"]

    def get_queryset(self):
        user = self.request.user
        accessible = get_user_platforms(user)
        return ChangelogTranslation.objects.filter(
            changelog__platform__in=accessible
        ).select_related("changelog", "updated_by")

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsEditor()]
        return [IsAuthenticated()]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class CustomerSupportTranslationViewSet(viewsets.ModelViewSet):
    """客服支援翻譯 CRUD。

    - 讀取：僅見有權限的文檔之客服支援翻譯。
    - 寫入：僅編輯及以上。
    """

    serializer_class = CustomerSupportTranslationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["customer_support", "language_code"]

    def get_queryset(self):
        user = self.request.user
        accessible = get_user_platforms(user)
        return CustomerSupportTranslation.objects.filter(
            customer_support__platform__in=accessible
        ).select_related("customer_support", "updated_by")

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsEditor()]
        return [IsAuthenticated()]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class SectionTranslationViewSet(viewsets.ModelViewSet):
    """章節翻譯 CRUD。

    - 讀取：僅見有權限的文檔之章節翻譯。
    - 寫入：僅編輯及以上。
    """

    serializer_class = SectionTranslationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["section", "language_code"]

    def get_queryset(self):
        user = self.request.user
        accessible = get_user_platforms(user)
        return SectionTranslation.objects.filter(
            section__platform__in=accessible
        ).select_related("section", "updated_by")

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsEditor()]
        return [IsAuthenticated()]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)
