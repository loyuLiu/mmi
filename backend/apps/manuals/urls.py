from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PlatformViewSet, SectionViewSet, ChangelogViewSet, CustomerSupportViewSet

app_name = "manuals"

router = DefaultRouter()
router.register("platforms", PlatformViewSet, basename="platform")
router.register("sections", SectionViewSet, basename="section")
router.register("changelogs", ChangelogViewSet, basename="changelog")
router.register("customer-supports", CustomerSupportViewSet, basename="customer-support")

urlpatterns = [
    path("", include(router.urls)),
]
