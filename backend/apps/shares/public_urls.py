"""公共分享鏈接路由（免登錄）。掛載於 /api/share/。"""
from django.urls import path

from .views import ShareChangelogView, ShareCustomerSupportView, ShareExportPdfView, ShareMetaView, ShareSearchView, ShareSectionView, ShareTreeView, ShareUnlockView

app_name = "shares_public"

urlpatterns = [
    path("<str:token>/", ShareMetaView.as_view(), name="meta"),
    path("<str:token>/unlock/", ShareUnlockView.as_view(), name="unlock"),
    path("<str:token>/tree/", ShareTreeView.as_view(), name="tree"),
    path("<str:token>/sections/<int:section_id>/", ShareSectionView.as_view(), name="section"),
    path("<str:token>/search/", ShareSearchView.as_view(), name="search"),
    path("<str:token>/changelogs/", ShareChangelogView.as_view(), name="changelogs"),
    path("<str:token>/customer-supports/", ShareCustomerSupportView.as_view(), name="customer-supports"),
    path("<str:token>/export-pdf/", ShareExportPdfView.as_view(), name="export-pdf"),
]
