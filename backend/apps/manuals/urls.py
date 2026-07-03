from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    PlatformViewSet, PlatformTranslationViewSet,
    SectionViewSet, SectionTranslationViewSet,
    ChangelogViewSet, ChangelogTranslationViewSet,
    CustomerSupportViewSet, CustomerSupportTranslationViewSet
)

app_name = "manuals"

router = DefaultRouter()
router.register("platforms", PlatformViewSet, basename="platform")
router.register("platform-translations", PlatformTranslationViewSet, basename="platform-translation")
router.register("sections", SectionViewSet, basename="section")
router.register("translations", SectionTranslationViewSet, basename="translation")
router.register("changelogs", ChangelogViewSet, basename="changelog")
router.register("changelog-translations", ChangelogTranslationViewSet, basename="changelog-translation")
router.register("customer-supports", CustomerSupportViewSet, basename="customer-support")
router.register("customer-support-translations", CustomerSupportTranslationViewSet, basename="customer-support-translation")

urlpatterns = [
    path("", include(router.urls)),
]
