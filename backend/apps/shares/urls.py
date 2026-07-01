from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ShareLinkViewSet

app_name = "shares"

router = DefaultRouter()
router.register("", ShareLinkViewSet, basename="share-link")

urlpatterns = [
    path("", include(router.urls)),
]
