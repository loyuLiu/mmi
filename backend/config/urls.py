"""
URL 路由根配置。
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

api_v1 = [
    path("site-config/", include("apps.sitesettings.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("manuals/", include("apps.manuals.urls")),
    path("media/", include("apps.media_assets.urls")),
    path("shares/", include("apps.shares.urls")),
    path("share/", include("apps.shares.public_urls")),
]

urlpatterns = [
    path("api/", include((api_v1, "api"), namespace="api")),
]

# 開發環境由 Django 直接提供媒體檔案；生產環境由 Nginx 提供
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
