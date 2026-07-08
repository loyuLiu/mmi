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
