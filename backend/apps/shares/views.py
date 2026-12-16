from django.db.models import F
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEditor
from apps.manuals.models import PlatformTranslation, Section
from apps.manuals.search import search_sections
from apps.manuals.tree_utils import build_section_subtree, build_section_tree

from .models import ShareLink
from .serializers import (
    ShareLinkReadSerializer,
    ShareLinkWriteSerializer,
)


# ===================================================================
# 管理端：分享鏈接 CRUD（編輯及以上）
# ===================================================================
class ShareLinkViewSet(viewsets.ModelViewSet):
    queryset = (
        ShareLink.objects.select_related("platform", "section", "created_by")
        .order_by("-created_at")
    )
    lookup_field = "token"
    lookup_value_regex = "[^/]+"
    permission_classes = [IsEditor]
    filterset_fields = ["platform", "is_active"]
    search_fields = ["title", "token"]
    ordering_fields = ["created_at", "view_count"]

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return ShareLinkWriteSerializer
        return ShareLinkReadSerializer

    def _read(self, instance):
        return ShareLinkReadSerializer(instance, context=self.get_serializer_context()).data

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(self._read(serializer.instance), status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(self._read(serializer.instance))


# ===================================================================
# 公共訪問：免登錄
# ===================================================================
def _authorize_share(link: ShareLink, request, require_password: bool = True):
    """回傳 (ok, error_response_or_None)。"""
    if not link.is_active:
        return False, Response({"status": "revoked", "detail": "此分享鏈接已停用。"},
                               status=status.HTTP_410_GONE)
    if link.is_expired:
        return False, Response({"status": "expired", "detail": "此分享鏈接已過期。"},
                               status=status.HTTP_410_GONE)
    if link.view_limit_reached:
        return False, Response({"status": "limit", "detail": "此分享鏈接的訪問次數已達上限。"},
                               status=status.HTTP_410_GONE)
    if require_password and link.has_password:
        pwd = request.headers.get("X-Share-Password") or request.query_params.get("password") or ""
        if not link.check_password(pwd):
            return False, Response({"status": "need_password", "detail": "需要密碼。"},
                                   status=status.HTTP_403_FORBIDDEN)
    return True, None


class ShareMetaView(APIView):
    """分享鏈接公開元資料（每次開啟頁面計一次訪問）。"""

    permission_classes = [AllowAny]

    def get(self, request, token):
        link = get_object_or_404(ShareLink, token=token)

        logo = link.platform.logo
        
        # 獲取平臺翻譯
        platform_translations = PlatformTranslation.objects.filter(
            platform=link.platform
        ).values('language_code', 'title', 'description')
        
        body = {
            "token": link.token,
            "title": link.title or link.platform.title,
            "platform_title": link.platform.title,
            "platform_logo_url": request.build_absolute_uri(logo) if logo else "",
            "scope_display": link.scope_display,
            "has_password": link.has_password,
            "need_password": False,
            "view_count": link.view_count,
            "max_views": link.max_views,
            "expires_at": link.expires_at,
            "allow_export_pdf": link.allow_export_pdf,
            "changelog_count": link.platform.changelogs.count(),
            "customer_support_count": link.platform.customer_supports.count(),
            "languages": link.platform.languages or ["zh-hant"],
            "default_language": link.platform.default_language or "zh-hant",
            "footer_copyright": link.platform.footer_copyright or "",
            "website_url": link.platform.website_url or "",
            "favicon_url": request.build_absolute_uri(link.favicon) if link.favicon else "",
            "translations": list(platform_translations),
        }

        # 不可用狀態優先判斷
        if not link.is_active:
            return Response({**body, "status": "revoked", "detail": "此分享鏈接已停用。"},
                            status=status.HTTP_410_GONE)
        if link.is_expired:
            return Response({**body, "status": "expired", "detail": "此分享鏈接已過期。"},
                            status=status.HTTP_410_GONE)
        if link.view_limit_reached:
            return Response({**body, "status": "limit", "detail": "訪問次數已達上限。"},
                            status=status.HTTP_410_GONE)

        # 通過限制後才計一次訪問（atomic）
        ShareLink.objects.filter(pk=link.pk).update(view_count=F("view_count") + 1)
        body["view_count"] = link.view_count + 1

        # 設有密碼 → 提示前端先解鎖（不在此處校驗密碼）
        if link.has_password:
            body["need_password"] = True

        body["status"] = "ok"
        return Response(body, status=status.HTTP_200_OK)


class ShareUnlockView(APIView):
    """驗證分享密碼。"""

    permission_classes = [AllowAny]

    def post(self, request, token):
        link = get_object_or_404(ShareLink, token=token)
        if not link.is_active or link.is_expired or link.view_limit_reached:
            return Response({"detail": "此分享鏈接不可用。"}, status=status.HTTP_410_GONE)
        if not link.has_password:
            return Response({"ok": True})
        pwd = request.data.get("password", "")
        if link.check_password(pwd):
            return Response({"ok": True})
        return Response({"detail": "密碼錯誤。"}, status=status.HTTP_403_FORBIDDEN)


class ShareTreeView(APIView):
    """分享範圍內的章節樹。"""

    permission_classes = [AllowAny]

    def get(self, request, token):
        link = get_object_or_404(ShareLink, token=token)
        ok, err = _authorize_share(link, request, require_password=True)
        if not ok:
            return err
        lang = request.query_params.get("lang")
        if link.section_id:
            tree = build_section_subtree(link.section, lang=lang)
        else:
            tree = build_section_tree(link.platform, lang=lang)
        return Response({"scope_section_id": link.section_id, "tree": tree})


class ShareSectionView(APIView):
    """分享範圍內的單一章節內容。"""

    permission_classes = [AllowAny]

    def get(self, request, token, section_id):
        link = get_object_or_404(ShareLink, token=token)
        ok, err = _authorize_share(link, request, require_password=True)
        if not ok:
            return err
        try:
            section = Section.objects.get(pk=section_id, platform=link.platform)
        except Section.DoesNotExist:
            raise Http404
        # 範圍校驗：若限定章節，該節須為範圍節點本身或其後代
        if link.section_id and not section.path.startswith(link.section.path):
            return Response({"detail": "此章節不在分享範圍內。"}, status=status.HTTP_403_FORBIDDEN)
        
        # 獲取翻譯
        from apps.manuals.serializers import SectionTranslationSerializer
        translations = section.translations.all()
        
        return Response({
            "id": section.pk,
            "title": section.title,
            "content_html": section.content_html,
            "content_markdown": section.content_markdown,
            "depth": section.depth,
            "translations": SectionTranslationSerializer(translations, many=True).data,
        })


class ShareSearchView(APIView):
    """分享鏈接範圍內關鍵字搜索。"""

    permission_classes = [AllowAny]

    def get(self, request, token):
        link = get_object_or_404(ShareLink, token=token)
        ok, err = _authorize_share(link, request, require_password=True)
        if not ok:
            return err
        q = request.query_params.get("q", "").strip()
        lang = request.query_params.get("lang")
        scope_path = link.section.path if link.section_id else None
        results = search_sections(link.platform_id, q, scope_path=scope_path, lang=lang) if q else []
        return Response({"query": q, "results": results})


class ShareChangelogView(APIView):
    """分享鏈接對應文檔的更新日志（免登錄）。"""

    permission_classes = [AllowAny]

    def get(self, request, token):
        link = get_object_or_404(ShareLink, token=token)
        ok, err = _authorize_share(link, request, require_password=True)
        if not ok:
            return err
        from apps.manuals.models import Changelog
        from apps.manuals.serializers import ChangelogSerializer
        lang = request.query_params.get("lang")
        changelogs = Changelog.objects.filter(platform=link.platform).select_related("created_by")
        return Response(ChangelogSerializer(changelogs, many=True, context={"request": request, "lang": lang}).data)


class ShareCustomerSupportView(APIView):
    """分享鏈接對應文檔的客服支援（免登錄）。"""

    permission_classes = [AllowAny]

    def get(self, request, token):
        link = get_object_or_404(ShareLink, token=token)
        ok, err = _authorize_share(link, request, require_password=True)
        if not ok:
            return err
        from apps.manuals.models import CustomerSupport
        from apps.manuals.serializers import CustomerSupportSerializer
        lang = request.query_params.get("lang")
        supports = CustomerSupport.objects.filter(platform=link.platform).select_related("created_by")
        return Response(CustomerSupportSerializer(supports, many=True, context={"request": request, "lang": lang}).data)


class ShareExportPdfView(APIView):
    """分享鏈接導出 PDF（免登錄，需允許匯出）。"""

    permission_classes = [AllowAny]

    @staticmethod
    def _escape(text):
        """輕量 HTML 轉義。"""
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    def post(self, request, token):
        from django.http import HttpResponse
        from weasyprint import HTML

        link = get_object_or_404(ShareLink, token=token)
        ok, err = _authorize_share(link, request, require_password=True)
        if not ok:
            return err

        if not link.allow_export_pdf:
            return Response({"detail": "此文檔不允許匯出 PDF。"}, status=status.HTTP_403_FORBIDDEN)

        platform = link.platform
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

        # 範圍校驗：若限定章節，僅包含範圍內章節
        if link.section_id:
            sections = [s for s in sections if s.path.startswith(link.section.path)]

        # 獲取平臺翻譯（封面標題和描述）
        platform_title = link.title or platform.title
        platform_desc = platform.description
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
