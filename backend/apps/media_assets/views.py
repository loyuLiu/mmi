from django.db.models import FileField
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEditor

from .models import Media, MediaFolder
from .serializers import MediaFolderSerializer, MediaSerializer


def _detect_type(uploaded) -> str:
    ct = uploaded.content_type or ""
    if ct.startswith("image/"):
        return Media.Type.IMAGE
    if ct.startswith("video/"):
        return Media.Type.VIDEO
    return Media.Type.FILE


def _save_media(uploaded, user) -> Media:
    media = Media(
        uploader=user,
        file=uploaded,
        original_name=uploaded.name,
        size=uploaded.size,
        content_type=uploaded.content_type or "",
        type=_detect_type(uploaded),
    )
    media.save()
    return media


class MediaPagination(PageNumberPagination):
    page_size = 24
    page_size_query_param = "page_size"
    max_page_size = 200


class MediaViewSet(viewsets.ModelViewSet):
    """媒體庫：列表（篩選/搜尋）/ 上傳 / 重命名 / 刪除 / 批量刪除。僅編輯以上。"""

    queryset = Media.objects.all()
    serializer_class = MediaSerializer
    permission_classes = [IsEditor]
    pagination_class = None
    filterset_fields = ["type"]
    search_fields = ["original_name"]
    ordering_fields = ["created_at", "size"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        folder = self.request.query_params.get("folder")
        if folder == "" or folder == "root":
            qs = qs.filter(folder__isnull=True)
        elif folder:
            qs = qs.filter(folder_id=folder)
        return qs

    def create(self, request, *args, **kwargs):
        f = request.FILES.get("file")
        if not f:
            return Response(
                {"detail": "未提供檔案。"}, status=status.HTTP_400_BAD_REQUEST
            )
        media = _save_media(f, request.user)
        folder_id = request.data.get("folder")
        if folder_id:
            media.folder_id = folder_id
            media.save(update_fields=["folder"])
        return Response(
            MediaSerializer(media, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        media = self.get_object()
        new_name = request.data.get("original_name", "").strip()
        folder = request.data.get("folder")
        if new_name:
            media.original_name = new_name
        if folder is not None:
            media.folder_id = folder if folder else None
        media.save()
        return Response(MediaSerializer(media, context={"request": request}).data)

    def destroy(self, request, *args, **kwargs):
        media = self.get_object()
        if media.file:
            media.file.delete(save=False)
        media.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["post"], url_path="batch-delete")
    def batch_delete(self, request):
        ids = request.data.get("ids", [])
        if not ids:
            return Response({"detail": "未提供要刪除的 ID。"}, status=status.HTTP_400_BAD_REQUEST)
        media_list = Media.objects.filter(pk__in=ids)
        for media in media_list:
            if media.file:
                media.file.delete(save=False)
        deleted, _ = media_list.delete()
        return Response({"deleted": deleted})

    @action(detail=False, methods=["post"], url_path="batch-move")
    def batch_move(self, request):
        ids = request.data.get("ids", [])
        folder_id = request.data.get("folder")
        if not ids:
            return Response({"detail": "未提供要移動的 ID。"}, status=status.HTTP_400_BAD_REQUEST)
        folder = None
        if folder_id:
            try:
                folder = MediaFolder.objects.get(pk=folder_id)
            except MediaFolder.DoesNotExist:
                return Response({"detail": "目標文件夾不存在。"}, status=status.HTTP_400_BAD_REQUEST)
        Media.objects.filter(pk__in=ids).update(folder=folder)
        return Response({"moved": len(ids)})


class MediaFolderViewSet(viewsets.ModelViewSet):
    """媒體文件夾 CRUD。僅編輯以上。"""

    queryset = MediaFolder.objects.all()
    serializer_class = MediaFolderSerializer
    permission_classes = [IsEditor]

    def get_queryset(self):
        qs = super().get_queryset()
        parent = self.request.query_params.get("parent")
        if parent == "" or parent == "root":
            qs = qs.filter(parent__isnull=True)
        elif parent:
            qs = qs.filter(parent_id=parent)
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def destroy(self, request, *args, **kwargs):
        folder = self.get_object()
        # 將文件夾內的文件移至根目錄
        folder.files.update(folder=None)
        # 遞迴刪除子文件夾
        folder.children.all().delete()
        folder.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class VditorUploadView(APIView):
    """Vditor 編輯器專用上傳端點。

    回傳 Vditor 約定的格式：
      {"msg":"","code":0,"data":{"errFiles":[],"succMap":{"檔名":"公開URL"}}}
    """

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        files = request.FILES.getlist("file[]") or request.FILES.getlist("file")
        succ: dict[str, str] = {}
        err: list[str] = []
        for f in files:
            try:
                media = _save_media(f, request.user)
                succ[f.name] = request.build_absolute_uri(media.file.url)
            except Exception:  # noqa: BLE001
                err.append(f.name)
        return Response(
            {"msg": "", "code": 0, "data": {"errFiles": err, "succMap": succ}},
            status=status.HTTP_200_OK,
        )
