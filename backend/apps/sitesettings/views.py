from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsSuperAdmin

from .models import SiteSetting
from .serializers import SiteSettingSerializer


class SiteConfigView(APIView):
    """站點設定：GET 公開（前端啟動時套用 logo/favicon）；PUT 僅超管。

    logo / favicon 為「媒體庫」檔案的相對 URL。上傳請走 /api/media/（自動入庫），
    再將回傳的 path 設為此處的 logo / favicon。
    """

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), IsSuperAdmin()]

    def get(self, request):
        s = SiteSetting.get_solo()
        return Response(
            SiteSettingSerializer(s, context={"request": request}).data
        )

    def put(self, request):
        s = SiteSetting.get_solo()
        serializer = SiteSettingSerializer(
            s, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            SiteSettingSerializer(s, context={"request": request}).data
        )
