from django.urls import path

from .views import SiteConfigView

app_name = "sitesettings"

urlpatterns = [
    path("", SiteConfigView.as_view(), name="site-config"),
]
