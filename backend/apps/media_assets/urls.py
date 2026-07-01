from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import MediaFolderViewSet, MediaViewSet, VditorUploadView

app_name = "media_assets"

router = DefaultRouter()
router.register("folders", MediaFolderViewSet, basename="media-folder")
router.register("", MediaViewSet, basename="media")

urlpatterns = [
    path("vditor-upload/", VditorUploadView.as_view(), name="vditor-upload"),
    path("", include(router.urls)),
]
