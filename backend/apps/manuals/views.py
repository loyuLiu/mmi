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
